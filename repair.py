"""Post-hoc test. Can a deterministic adapter recover legal fills from model phrases?"""
import csv,json
from collections import Counter
from corpus import *
from models import clean, MODELS

def recover(raw,ss):
    """Pick the last valid visible token in each proposed phrase, without seeing gold."""
    try: proposed=json.loads(raw)["picks"]
    except (ValueError,TypeError,KeyError):return []
    if not isinstance(proposed,list):return []
    visible={w.upper() for s in ss for w,p in s if word(w)}
    picks=[]
    for item in proposed[:3]:
        if not isinstance(item,str):continue
        for token in reversed(item.upper().split()):
            if token in visible and token not in picks:
                picks.append(token);break
    return picks

def analyze():
    rows={d["id"]:d for d in panel(docs())}
    outcomes={}
    for p in (RESULTS/"local").glob("*.json"):
        r=load(p); key=r["model"],r["view"],r["id"]
        if r["id"] not in rows:continue
        if key in outcomes:raise ValueError("Mixed local configurations")
        d=rows[r["id"]]; ss=read(d["s"],r["view"])
        a=clean(r["raw"],ss);b=recover(r["raw"],ss)
        assert a==r["picks"]
        outcomes[key]=(a,b,eligible_gold(d))
    summary=[]
    for m in MODELS:
        for v in VIEWS:
            for k,mode in enumerate(["strict","last_valid_token"]):
                sets=[outcomes[m,v,i] for i in rows]
                valid=sum(len(x[k]) for x in sets)
                hits=sum(len(set(x[k]) & x[2]) for x in sets)
                summary.append(dict(model=m,view=v,postprocess=mode,slots=3*len(sets),valid=valid,hits=hits,
                       precision=hits/(3*len(sets)),match_when_valid=hits/max(1,valid)))
    dump(RESULTS/"repair.json",summary)
    for r in summary:print(r["model"],r["view"],r["postprocess"],r["valid"],r["hits"])
if __name__=="__main__":analyze()

