"""Creation, audit and replay with no feedback from the comparison arm."""
from .news import ROOT,extract,digest,save,asdict,TOPICS
from .recent import TRAIN,FINAL,read_day,fetch_dates,CACHE
from .player import replay,LIMITS,coords
from .grid import layouts,publish
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import argparse, json, re, copy

BASE={"rule":"editorial","observed":{k:[0,0] for k in ("headline","specialist","outside")}}
RUN=ROOT/"private"/"december"
def band(s):
    return max(0,5-s,s-6)
def category(topic,depth,who):
    if depth=="headline":return "headline"
    return "specialist" if topic+"_fan"==who else "outside"

def predict(slots,policy):
    odds={k:(hits+1)/(n+2) for k,(hits,n) in policy["observed"].items()}
    return [sum(odds[category(s.e.story.topic,s.e.depth,p)] for s in slots) for p in LIMITS]

def select(choices,policy):
    def rank(slots):
        cross=Counter(p for s in slots for p in s.points())
        merit=sum(s.e.prominence for s in slots)+.25*sum(v>1 for v in cross.values())
        if policy["rule"]=="editorial":return (merit,)
        expected=predict(slots,policy)
        losses=list(map(band,expected))
        return -max(losses),-sum(losses),-sum(abs(x-5.5) for x in expected),merit
    return max(choices,key=rank)

def update(previous,puzzle,audit,traces):
    state=copy.deepcopy(previous)
    entries={w["id"]:w for w in puzzle["words"]}
    for who,events in traces.items():
        for event in events:
            key=event["word"]
            bucket=category(entries[key]["topic"],audit[key]["depth"],who)
            state["observed"][bucket][0]+=int(event["correct"])
            state["observed"][bucket][1]+=1
    # Switch algorithms only after evidence of a miss against the per-persona goal.
    if any(band(x["words_solved"]) for x in puzzle["plays"]):
        state["rule"]="minimax"
    return state

def verify(puzzle,stories):
    """Check geometry, source provenance and all three deterministic play logs."""
    if len(puzzle["words"])!=8:raise ValueError("Entry count")
    filled={}; starts=sorted({(w["row"],w["col"]) for w in puzzle["words"]})
    sources={s.url:s for s in stories}
    for w in puzzle["words"]:
        a=w["answer"];story=sources[w["source"]["url"]]
        if w["source"]!=story.source() or story.published_date!=puzzle["news_date"] or w["topic"]!=story.topic:raise ValueError("Date/source mismatch")
        if not re.fullmatch("[A-Z]{3,9}",a) or a in re.sub("[^A-Z]","",w["clue"].upper()):raise ValueError("Illegal fill")
        if w["clue"].count("___")!=1 or w["clue"].replace("___",a).lower() not in (story.title+"\n"+story.body).lower():raise ValueError("Unsupported clause")
        label=str(starts.index((w["row"],w["col"]))+1)+w["direction"][0].upper()
        if w["id"]!=label:raise ValueError("Numbering")
        for pt,ch in zip(coords(w),a):
            if min(pt)<1 or max(pt)>9 or filled.setdefault(pt,ch)!=ch:raise ValueError("Bad crossing")
    for field in ("answer","id"):
        if len({w[field] for w in puzzle["words"]})!=8:raise ValueError("Duplicate entry")
    rows=["".join(filled.get((r,c),"#") for c in range(1,10)) for r in range(1,10)]
    if puzzle["grid"]!=rows:raise ValueError("Grid mismatch")
    actual=set()
    for r,c in filled:
        for dr,dc,d in [(1,0,"down"),(0,1,"across")]:
            if (r-dr,c-dc) in filled:continue
            i,j=r,c; run=""
            while (i,j) in filled:
                run+=filled[i,j];i+=dr;j+=dc
            if len(run)>1:actual.add((run,r,c,d))
    if actual!={(w["answer"],w["row"],w["col"],w["direction"]) for w in puzzle["words"]}:raise ValueError("Accidental run")
    seen={next(iter(filled))}
    while True:
        more={(i+di,j+dj) for i,j in seen for di,dj in [(0,1),(0,-1),(1,0),(-1,0)]}&filled.keys()
        if more<=seen:break
        seen.update(more)
    if len(seen)!=len(filled):raise ValueError("Disconnected")
    if puzzle["plays"]!=replay(puzzle,stories)[0]:raise ValueError("Trace mismatch")
    if (ROOT/"check_puzzle.py").exists():
        from check_puzzle import check
        errors=check(puzzle)
        if errors:raise ValueError(errors)

def scores(logs):return [p["words_solved"] for p in logs]
def board_key(slots):return digest([(s.e.answer,s.r,s.c,s.d,s.e.clue) for s in slots])
def execute(days,folder,state,learning):
    seen=set();records=[]
    if len(days)!=len(set(days)) or learning and set(days)&set(FINAL):raise ValueError("Invalid learning dates")
    for i,day in enumerate(days,1):
        stories=read_day(day,seen)
        entries=extract(stories)
        choices=layouts(entries,day)
        picked=select(choices,state)
        pid=("round-" if learning else "final-")+str(i)
        board,audit=publish(picked,day,pid)
        board["plays"],trace=replay(board,stories)
        verify(board,stories)
        before=state
        if learning:state=update(before,board,audit,trace)
        # Compare with the original creator on exactly the same options, after update.
        baseline=select(choices,BASE)
        control,_=publish(baseline,day,"reference")
        control["plays"],_=replay(control,stories)
        verify(control,stories)
        views={m:scores(replay(board,stories,m)[0]) for m in ("lead","skim")}
        views["no_letters"]=scores(replay(board,stories,letters=False)[0])
        row=dict(day=day,snapshot=digest([asdict(a) for a in stories]),stories=len(stories),candidates=len(entries),
                 legal=len(choices),board=board_key(picked),changed=board_key(picked)!=board_key(baseline),
                 scores=scores(board["plays"]),baseline=scores(control["plays"]),research=views,
                 headlines=sum(s.e.depth=="headline" for s in picked),
                 before=before,after=state,unreached=[8-len(x["attempts"]) for x in board["plays"]],
                 decision=("Freeze" if not learning else "Switch from editorial ranking to worst-persona band distance" if state["rule"]!=before["rule"] else "Refresh evidence counts from reached attempts only"),
                 forecasts=[round(n,2) for n in predict(picked,before)] if before["rule"]!="editorial" else None)
        records.append(row)
        save(folder/"puzzles"/(pid+".json"),board)
        save(folder/"audit"/(pid+".json"),dict(traces=trace,evidence=audit,baseline=control))
        print(day,len(choices),row["scores"],"initial",row["baseline"],row["decision"],flush=True)
    save(folder/"policy.json",state)
    save(folder/"summary.json",records)
    if learning:
        (folder/"improvement.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records),encoding="utf8")
    return records

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["learn","final"],nargs="?",default="learn")
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    learning=args.mode=="learn";days=TRAIN if learning else FINAL
    if args.fetch:fetch_dates(days)
    if not all((CACHE/day/(t+".json")).exists() for day in days for t in TOPICS):
        raise SystemExit("Missing snapshots. Retry with --fetch.")
    policy=BASE if learning else json.loads((RUN/"learn"/"policy.json").read_text())
    records=execute(days,RUN/args.mode,policy,learning)
    from .review import build
    build(RUN/args.mode)
    if learning:save(ROOT/"results"/"recent-learning.json",records)
if __name__=="__main__":main()

