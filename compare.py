"""Score a complete model-by-article-by-view panel. Never mix revisions silently."""
from corpus import *
from models import MODELS
import csv, statistics
from collections import defaultdict

def compare(n=6,hosted_models=None):
    names=hosted_models or MODELS
    folder="hosted" if hosted_models else "local"
    prefix="hosted" if hosted_models else "llm"
    chosen=panel(docs(),n)
    outputs={}
    revisions=defaultdict(set)
    for p in sorted((RESULTS/folder).glob("*.json")):
        raw=load(p)
        if hosted_models: raw["revision"]=raw.get("resolved_model",raw["model"])
        if raw["id"] not in {r["id"] for r in chosen} or raw["model"] not in names:continue
        k=(raw["model"],raw["view"],raw["id"])
        if k in outputs: raise ValueError(f"Duplicate experimental configuration for {k}. Archive old cache separately.")
        outputs[k]=raw
        revisions[raw["model"]].add(raw["revision"])
    if any(len(v)!=1 for v in revisions.values()):raise ValueError("Mixed model revisions")
    missing=[(m,v,r["id"]) for m in names for v in VIEWS for r in chosen if (m,v,r["id"]) not in outputs]
    if missing:raise ValueError(f"Missing {len(missing)} trials. Run python models.py to resume.")
    result=[];summ=[];agreement=[]
    for m in names:
        for v in VIEWS:
            group=[]
            for d in chosen:
                raw=outputs[m,v,d["id"]]
                selected=raw["picks"]
                hits=[w for w in selected if w in eligible_gold(d)]
                record=dict(model=m,view=v,id=d["id"],revision=raw["revision"],picks=" ".join(selected),
                    matches=" ".join(hits),hits=len(hits),invalid_slots=3-len(selected),seconds=raw["seconds"])
                result.append(record);group.append(record)
            summ.append(dict(model=m,view=v,n=len(group),hits=sum(x["hits"] for x in group),
                slots=3*len(group),missing=sum(x["invalid_slots"] for x in group),
                median_seconds=statistics.median(x["seconds"] for x in group)))
    for v in VIEWS:
        for r in chosen:
            a,b=[set(outputs[m,v,r["id"]]["picks"]) for m in names]
            agreement.append(dict(view=v,id=r["id"],common=sorted(a&b),union=len(a|b),
                     jaccard=len(a&b)/max(1,len(a|b))))
    dump(RESULTS/f"{prefix}_summary.json",dict(summary=summ,overlap=agreement))
    with (RESULTS/f"{prefix}_decisions.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
    for entry in summ:print(entry)
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("--hosted",nargs=2)
    ap.add_argument("--n",default=6,type=int)
    args=ap.parse_args()
    compare(args.n,args.hosted)

