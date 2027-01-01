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
START = dict(headlines=4,depth=10,direct=2,focus="balanced",links=3,
             counts={"headline":[9,10],"specialist":[8,10],"outside":[1,10]})
OUT = ROOT / "submission-fast"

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
    decision=ask("review",'Each fan should solve 5 or 6. Choose one exact menu edit or hold. Headlines help all, focus prioritizes topic details, links target headline-detail crossings, depth is context words, direct is clue clarity. Use outcomes only. Return {"control":"hold","value":null,"reason":"short diagnosis","prediction":"next scores or effect"}.',
        dict(scores=dict(zip(LIMITS,scores)),events=events,updated=after,menu=menu))
    key=decision.get("control")
    val=decision.get("value")
    if not isinstance(key,str) or key not in menu or not any(type(val)==type(x) and val==x for x in menu[key]):
        return after,dict(control="hold",value=None,reason="Invalid edit declined. Updated empirical rates only.",prediction="No manual adjustment.")
    if key!="hold":
        after[key]=val
    return after,{k:decision.get(k) for k in ("control","value","reason","prediction")}

def run(ask):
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
                     expected=expected,traces=traces,layouts=len(boards))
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

