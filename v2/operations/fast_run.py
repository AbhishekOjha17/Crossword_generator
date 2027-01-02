"""Five automatic updates, then three games with the fifth policy locked."""
import argparse, copy, json, re
from dataclasses import asdict
from pathlib import Path
from daily import grid, recent
from daily.engine import band, category
from daily.news import ROOT, TOPICS, digest, extract
from daily.player import LIMITS
from v2.experiment import pinned
from v2.provider import save, read
from .fast_api import Client, HOME
from .worker import exclusive
from .batch import play

DATES = ["2026-12-"+str(i) for i in range(25,32)]+["2027-01-01"]
# [A5] starting policy: 3 headline slots, the best measured composition (was 4).
START = dict(headlines=3,depth=10,direct=2,focus="balanced",links=3,
             counts={"headline":[9,10],"specialist":[8,10],"outside":[1,10]})
OUT = ROOT / "submission-fast"
BAND = (5, 6)
# Measured on both recorded runs: 40 of 136 outside-topic clues were solved (0.294).
# At that rate the expected chance a board passes is 0.30 at 2 headline slots,
# 0.42 at 3, 0.31 at 4 and 0.12 at 5, so the table moves headlines toward 3 and stops.
# [A6] headline moves target this count and stop, instead of moving away from the optimum.
BEST_HEADLINES = 3

# [A1] reviewer prompt: a numbered decision table replaces free choice and the copyable example.
REVIEW = """Review one day of a three-reader crossword experiment and choose at most one setting change for the next day.

The three readers are sports_fan, entertainment_fan and current_affairs_fan. Each should solve 5 or 6 of the 8 clues. A reader above 6 is over the band, a reader below 5 is under the band, a reader at 5 or 6 is in band.

Apply this decision table. Read the lines in order and stop at the first line that matches the scores you were given.

1. Every reader is in band: choose hold. Do not change a setting when the scores are already right.
2. Every reader is over the band: move the headline count one step toward 3, the count with the best measured composition. If the board already carries 3 headline slots, choose hold, because more body slots only give each reader more clues it cannot read.
3. Every reader is under the band: move the headline count one step toward 3. If it already carries 3, choose hold.
4. At least one reader is over and at least one is under: choose focus, set to the topic of the lowest under reader. If focus is already that topic, choose depth two higher when that reader's empty guesses are at least its wrong guesses, otherwise directness one higher.
5. Exactly one reader is out of band and that reader is over: if focus is set to that reader's topic, choose focus balanced. Otherwise choose focus set to the topic of the lowest in-band reader, unless focus is already there, in which case choose hold.
6. Exactly one reader is out of band and that reader is under: if focus is not set to that reader's topic, choose focus set to that reader's topic. Otherwise choose depth two higher when that reader's empty guesses are at least its wrong guesses, otherwise directness one higher.
7. A setting the table names is unavailable when the menu does not list it. Then choose hold and say in the reason which setting the table asked for.

The table uses headlines, focus, depth and directness. It never uses links. Never raise or lower a setting for every reader when only one reader is out of band, except where line 2 or line 3 applies. One edit only.

The payload holds the three scores, each reader's attempt counts, every attempt with its clue bucket and whether it was correct, the empirical counts after this day, the current settings, and the menu of legal edits. A setting is legal only when the menu lists the value you want for it.

How to read an attempt. An empty guess means the reader found no candidate that fitted the visible letters, so it lacked material or context. A wrong guess means the reader found a candidate and the clue or its excerpt misled it, so it needs a clearer clue or more crossing letters. The attempt counts give, per reader, how many attempts it made, how many it solved, how many were empty guesses and how many were wrong guesses.

Return one JSON object with exactly four fields: control, value, reason, prediction.
control is hold or one key of the menu.
value is null for hold, otherwise one exact value from that control's menu list.
reason is one sentence that names the reader you acted on, says whether that reader is over or under the band, and cites the attempt counts you read. For a hold, name the readers and say why the settings stay. A field name, a placeholder, a menu key or a copy of these instructions is not a reason.
prediction is one sentence giving the scores you expect next, or the effect you expect."""


def rank(slots, state):
    predictions=[]
    for fan in LIMITS:
        buckets=[category(s.e.story.topic,s.e.depth,fan) for s in slots]
        predictions.append(sum(state["counts"][k][0]/state["counts"][k][1] for k in buckets))
    costs = list(map(band,predictions))
    heads=sum(s.e.depth=="headline" for s in slots)
    bridges=sum(a.e.depth!=b.e.depth and bool(set(a.points()) & set(b.points()))
                for i,a in enumerate(slots) for b in slots[:i])
    focus=sum(s.e.story.topic==state["focus"] and s.e.depth=="body" for s in slots)
    return (max(costs),sum(costs),sum(abs(x-5.5) for x in predictions)
            +.22*abs(heads-state["headlines"])+.07*abs(bridges-state["links"])-.13*focus,
            -sum(s.e.prominence for s in slots))

def clues(puzzle,audit,state,ask):
    choices={}
    for w in puzzle["words"]:
        parts=w["clue"].split()
        k=next(i for i,x in enumerate(parts) if "___" in x)
        options=[]
        for n in (state["depth"]-2,state["depth"],state["depth"]+2):
            start=max(0,min(k-n//2,len(parts)-n))
            candidate=" ".join(parts[start:start+n])
            if candidate not in options:
                options.append(candidate)
        choices[w["id"]]=dict(answer=w["answer"],options=options)
    picks=ask("writer","Choose a self-contained accurate missing-word clue for each ID. "
        "Prefer a specific name or event and natural boundaries. Directness 1 subtle to 3 obvious. "
        'Return JSON mapping IDs to zero-based option indexes, e.g. {"1A":0}.',
        dict(direct=state["direct"],choices=choices))
    proposed={}
    for k,c in choices.items():
        i=picks.get(k)
        proposed[k]=c["options"][i if type(i)==int and 0<=i<len(c["options"]) else -1]
    review=ask("fact",'Flag ambiguous, misleading or unsupported fragments. Return {"reject":["1A"]} or {"reject":[]}.',
        {k:dict(reference=audit[k]["span"],clue=v,answer=choices[k]["answer"]) for k,v in proposed.items()})
    rejected=review.get("reject")
    for w in puzzle["words"]:
        k=w["id"]
        if isinstance(rejected,list) and k not in rejected:
            w["clue"]=proposed[k]
        filled=w["clue"].replace("___",w["answer"]).lower()
        if filled not in " ".join(audit[k]["span"].split()).lower():
            raise ValueError("Clue provenance failed")


# [A3] the table in code: the same scores, traces and policy always give the same decision.
def _topic(fan):
    return fan.removesuffix("_fan")

def _gap(score):
    return max(0, BAND[0] - score, score - BAND[1])

def _attempts(trace):
    empty = sum(1 for t in trace if not t.get("guess"))
    wrong = sum(1 for t in trace if t.get("guess") and not t.get("correct"))
    return dict(attempts=len(trace), empty=empty, wrong=wrong)

def _worst(fans, scores):
    order = list(LIMITS)
    return max(fans, key=lambda f: (_gap(scores[f]), abs(scores[f] - 5.5), -order.index(f)))

def _legal(menu, key, value):
    return any(type(value) is type(x) and value == x for x in menu.get(key, []))

def _headline_target(state):
    """One step toward the best measured composition, or None when already there."""
    if state["headlines"] > BEST_HEADLINES:
        return state["headlines"] - 1
    if state["headlines"] < BEST_HEADLINES:
        return state["headlines"] + 1
    return None

def rule_decision(state, scores, traces, menu):
    """The fixed decision table, applied to one day's scores and traces.

    Returns the single edit the table names, or hold. Nothing here reads a model reply,
    so the same scores, traces and policy always produce the same decision.
    """
    order = list(LIMITS)
    over = [f for f in order if scores[f] > BAND[1]]
    under = [f for f in order if scores[f] < BAND[0]]
    detail = {f: _attempts(traces[f]) for f in order}

    def pick(control, value, line, target=None, bucket=None):
        return dict(control=control, value=value, line=line, target=target,
                    bucket=bucket, detail=detail)

    def hold(line, target=None, bucket=None):
        return pick("hold", None, line, target, bucket)

    if not over and not under:
        return hold(1)
    if len(over) == 3:
        target = _headline_target(state)
        if target is not None and _legal(menu, "headlines", target):
            return pick("headlines", target, 2, _worst(over, scores), "over")
        return hold(8 if target is None else 7, _worst(over, scores), "over")
    if len(under) == 3:
        target = _headline_target(state)
        if target is not None and _legal(menu, "headlines", target):
            return pick("headlines", target, 3, _worst(under, scores), "under")
        return hold(8 if target is None else 7, _worst(under, scores), "under")
    if over and under:
        low = _worst(under, scores)
        d = detail[low]
        if _legal(menu, "focus", _topic(low)):
            return pick("focus", _topic(low), 4, low, "under")
        if d["empty"] >= d["wrong"] and _legal(menu, "depth", state["depth"] + 2):
            return pick("depth", state["depth"] + 2, 4, low, "under")
        if _legal(menu, "direct", state["direct"] + 1):
            return pick("direct", state["direct"] + 1, 4, low, "under")
        if _legal(menu, "depth", state["depth"] + 2):
            return pick("depth", state["depth"] + 2, 4, low, "under")
        return hold(7, low, "under")
    if over:
        high = _worst(over, scores)
        if state["focus"] == _topic(high):
            if _legal(menu, "focus", "balanced"):
                return pick("focus", "balanced", 5, high, "over")
            return hold(7, high, "over")
        inband = [f for f in order if f not in over]
        low = min(inband, key=lambda f: (scores[f], order.index(f)))
        if _legal(menu, "focus", _topic(low)):
            return pick("focus", _topic(low), 5, high, "over")
        return hold(5, high, "over")
    low = _worst(under, scores)
    d = detail[low]
    if state["focus"] != _topic(low) and _legal(menu, "focus", _topic(low)):
        return pick("focus", _topic(low), 6, low, "under")
    if d["empty"] >= d["wrong"] and _legal(menu, "depth", state["depth"] + 2):
        return pick("depth", state["depth"] + 2, 6, low, "under")
    if _legal(menu, "direct", state["direct"] + 1):
        return pick("direct", state["direct"] + 1, 6, low, "under")
    return hold(7, low, "under")

# [A4] reason and reply validation: accept only the table's decision, argued from the trace; one re-ask, then fall back.
def _reason(plan, state, scores):
    """A reason built from the rule's own decision, used when the reply cannot be accepted."""
    order = list(LIMITS)
    line = ", ".join(f"{f.replace('_fan', '')} {scores[f]}" for f in order)
    target = plan["target"]
    who = target.replace("_fan", "") if target else ""
    d = plan["detail"].get(target, {}) if target else dict(empty=0, wrong=0)
    if plan["control"] == "hold":
        if plan["line"] == 1:
            return f"{line} are all inside 5 to 6, so no setting changes."
        if plan["line"] == 8:
            return (f"{line} are all {plan['bucket']} the band, and the board already carries the "
                    f"best headline count ({BEST_HEADLINES}), so the settings stay and the rates update.")
        return (f"{line}: {who} is {plan['bucket']} the band, the setting the table names for it "
                f"is not in the menu, so no setting changes.")
    if plan["control"] == "headlines":
        step = "fewer" if plan["line"] == 2 else "more"
        return f"{line} are all {plan['bucket']} the band, so the board carries one {step} headline clue."
    if plan["control"] == "focus" and plan["bucket"] == "over":
        return (f"{who} is over at {scores[target]} with {d['empty']} empty and {d['wrong']} wrong "
                f"guesses, so focus leaves its topic and goes to {plan['value']}.")
    if plan["control"] == "focus":
        return (f"{who} is under at {scores[target]} with {d['empty']} empty and {d['wrong']} wrong "
                f"guesses, so focus moves to its topic and its body slots rise.")
    return (f"{who} is {plan['bucket']} at {scores[target]} with {d['empty']} empty and {d['wrong']} "
            f"wrong guesses, so {plan['control']} moves to {plan['value']}.")

def _reason_ok(reason, plan):
    """The reason must name the reader, its side of the band and the trace counts it read."""
    if not isinstance(reason, str):
        return False
    text = " ".join(reason.split()).lower()
    if len(text.split()) < 5:
        return False
    if text.strip(" .") in {"short diagnosis", "reason", "prediction", "none", "n/a", "hold"}:
        return False
    if re.fullmatch(r"[a-z_]+ (bucket )?(correcting|focus|links|headlines|depth|direct)?", text):
        return False
    if plan["control"] == "hold":
        if not any(word in text for word in ("band", "all three", "no change", "hold")):
            return False
        target = plan["target"]
        names = {target.lower(), target.replace("_fan", "").lower()} if target else set()
        return any(name in text for name in names) or "all three" in text or "readers" in text
    bucket = plan["bucket"]
    if not bucket or bucket not in text:
        return False
    target = plan["target"]
    names = {target.lower(), target.replace("_fan", "").lower()} if target else set()
    if not any(name in text for name in names) and "all three" not in text:
        return False
    return any(ch.isdigit() for ch in text)

def _accept(reply, plan, menu):
    """Accept a reply only when it is the rule's own decision, argued from the trace."""
    if not isinstance(reply, dict):
        return None, "Return one JSON object."
    key, value = reply.get("control"), reply.get("value")
    if not isinstance(key, str) or key not in menu:
        return None, "control must be hold or one key of the menu."
    if not _legal(menu, key, value):
        return None, f"value must be one of the values the menu lists for {key}."
    if key != plan["control"] or value != plan["value"]:
        return None, "That control and value are not the ones the decision table names for these scores."
    reason = reply.get("reason")
    if not _reason_ok(reason, plan):
        return None, ("The reason must name the reader the table acts on, say whether it is over or under "
                      "the band, and cite that reader's attempt counts. A field name or placeholder is not a reason.")
    prediction = reply.get("prediction")
    if not isinstance(prediction, str) or len(prediction.split()) < 4:
        return None, "prediction must be one sentence about the next scores or the expected effect."
    return dict(control=key, value=value, reason=" ".join(reason.split()),
                prediction=" ".join(prediction.split())), None

# [A2] reviewer payload now carries per-reader attempt counts, buckets, settings and the menu.
def update(state,scores,traces,buckets,ask):
    after=copy.deepcopy(state)
    events={}
    for fan,trace in traces.items():
        events[fan]=[]
        for t in trace:
            bucket=buckets[fan][t["word"]]
            count=after["counts"][bucket]
            count[0]+=int(t["correct"])
            count[1]+=1
            events[fan].append([t["word"],bucket,t["correct"]])
    menu={"hold":[None],"focus":[x for x in ("balanced",*TOPICS) if x!=state["focus"]]}
    for key,lo,hi,step in [("headlines",2,6,1),("depth",6,14,2),("direct",1,3,1),("links",1,6,1)]:
        menu[key]=[x for x in (state[key]-step,state[key]+step) if lo<=x<=hi]
    named=dict(zip(LIMITS,scores))
    plan=rule_decision(state,named,traces,menu)
    payload=dict(scores=named,attempts=plan["detail"],events=events,counts=after["counts"],
                 settings={k:state[k] for k in ("headlines","depth","direct","focus","links")},
                 menu=menu)
    reply=ask("review",REVIEW,copy.deepcopy(payload))
    chosen,complaint=_accept(reply,plan,menu)
    if chosen is None:
        correction=REVIEW+"\nCorrection: "+complaint+" Return the four fields again."
        reply=ask("review",correction,copy.deepcopy(payload))
        chosen,complaint=_accept(reply,plan,menu)
    if chosen is None:
        chosen=dict(control=plan["control"],value=plan["value"],
                    reason=_reason(plan,state,named),prediction="")
        chosen["rule_fallback"]=complaint
    if chosen["control"]!="hold":
        after[chosen["control"]]=chosen["value"]
    chosen["rule"]=dict(line=plan["line"],target=plan["target"],bucket=plan["bucket"],
                        detail=plan["detail"])
    return after,chosen

# [A7] refuse to resume a folder written by a different reviewer, which would replay old rows.
def _reviewer_guard():
    """Refuse to resume a folder written by a different reviewer prompt.

    A saved row.json is replayed without asking the model again, so a new reviewer
    against an old folder would silently reproduce the old submission.
    """
    stamp = HOME / "reviewer.txt"
    if stamp.exists() and stamp.read_text(encoding="utf8").strip() != digest(REVIEW):
        raise ValueError("This folder was written by a different reviewer prompt. Move "
                         + str(HOME) + " aside before rerunning, or the saved rows are replayed.")
    if not stamp.exists():
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(digest(REVIEW) + "\n", encoding="utf8")

def run(ask):
    _reviewer_guard()
    rows=[]
    seen=set()
    state=START
    for i,day in enumerate(DATES):
        ask.scope=day
        stories=recent.read_day(day,seen)
        path=HOME/day
        pinned(path/"inputs.json",dict(day=day,data=digest([asdict(s) for s in stories]),before=state))
        if (path/"row.json").exists():
            row=read(path/"row.json")
        else:
            boards=grid.layouts(extract(stories),day)
            slots=min(boards,key=lambda s:rank(s,state))
            puzzle,audit=grid.publish(slots,day,f"learn-{i+1}" if i<5 else f"final-{i-4}")
            clues(puzzle,audit,state,ask)
            buckets={f:{w["id"]:category(w["topic"],audit[w["id"]]["depth"],f) for w in puzzle["words"]} for f in LIMITS}
            # [A8] record the ranker's own prediction, not only the 0.5-threshold word list.
            rates={f:sum(state["counts"][b][0]/state["counts"][b][1] for b in mapping.values())
                   for f,mapping in buckets.items()}
            expected={f:[k for k,b in mapping.items() if state["counts"][b][0]*2>=state["counts"][b][1]]
                      for f,mapping in buckets.items()}
            pinned(path/"forecast.json",dict(words=puzzle["words"],expected=expected,boards=len(boards)))
            traces={}
            for fan in LIMITS:
                result,traces[fan]=play(puzzle,stories,fan,ask)
                puzzle["plays"].append(result)
            scores=[p["words_solved"] for p in puzzle["plays"]]
            after,review=update(state,scores,traces,buckets,ask) if i<5 else (state,dict(control="hold",value=None,reason="Frozen",prediction=""))
            row=dict(day=day,before=state,after=after,scores=scores,puzzle=puzzle,review=review,
                     expected=expected,predicted={f:round(v,1) for f,v in rates.items()},
                     traces=traces,layouts=len(boards))
            if i<5:
                alternative=min(boards,key=lambda s:rank(s,after))
                row["alternative"]=[s.e.answer for s in alternative]
            save(path/"row.json",row)
        if row["before"]!=state or i>=5 and row["after"]!=state:
            raise ValueError("Policy mismatch")
        if (ROOT/"check_puzzle.py").exists():
            from check_puzzle import check
            errors=check(row["puzzle"])
            if errors:
                raise ValueError(errors)
        state=row["after"]
        if i==4:
            pinned(HOME/"frozen.json",state)
        rows.append(row)
        print("Finished",day,row["scores"],row["review"]["control"],flush=True)
    from .fast_report import export
    OUT.mkdir(exist_ok=True)
    export(OUT,rows,len(ask.log))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--groq-free",action="store_true",required=True)
    parser.add_argument("--max-calls",type=int,default=90)
    args=parser.parse_args()
    HOME.mkdir(parents=True,exist_ok=True)
    with exclusive(HOME/"lock"):
        run(Client(args.max_calls))
