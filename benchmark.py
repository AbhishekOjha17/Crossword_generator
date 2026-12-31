"""Compare input views and supervised selectors against reader-annotated news."""
from collections import defaultdict
import csv, math, os, platform
for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
from corpus import *

FEATURES=["log_count","first_position","spread","proper_noun","uppercase","length","lead_sentence","repeat_sentences","idf","frequency_x_idf","adjacent_number"]
def features(ss,idf,unknown):
    positions=defaultdict(list)
    num_tokens=sum(map(len,ss))
    i=0
    for j,s in enumerate(ss):
        for k,(w,t) in enumerate(s):
            if word(w) and t.startswith(("NN","JJ")):
                positions[w.upper()].append((i,j,t,w,int(any(p=="CD" for _,p in s[max(0,k-2):k+3]))))
            i+=1
    out={}
    for w,oc in positions.items():
        freq=math.log1p(len(oc))
        inv=idf.get(w,unknown)
        out[w]=[freq,oc[0][0]/num_tokens,(oc[-1][0]-oc[0][0])/num_tokens,
                sum(p.startswith("NNP") for i,j,p,a,b in oc)/len(oc),int(oc[0][3].isupper()),
                len(w)/9,int(oc[0][1]==0),math.log(len(set(j for i,j,p,a,b in oc))),
                inv,freq*inv,max(o[-1] for o in oc)]
    return out

def score(picks,gold):
    hits=[int(w in gold) for w in picks[:3]]
    return dict(precision=sum(hits)/3,hit=int(any(hits)),recall=sum(hits)/len(gold) if gold else 0,
                reciprocal=next((1/i for i,h in enumerate(hits,1) if h),0))

def mean(rows):
    return {k:float(np.mean([r[k] for r in rows])) for k in ("precision","hit","recall","reciprocal")}

def bootstrap(a,b):
    assert [r["id"] for r in a]==[r["id"] for r in b]
    by_group=defaultdict(list)
    for x,y in zip(a,b):by_group[x["group"]].append(x["precision"]-y["precision"])
    vals=np.array([[sum(v),len(v)] for v in by_group.values()])
    draws=np.random.default_rng(811).integers(len(vals),size=(2000,len(vals)))
    sums=vals[draws].sum(axis=1)
    lo,hi=np.quantile(sums[:,0]/sums[:,1],[.025,.975])
    return [float(sum(vals[:,0])/sum(vals[:,1])),float(lo),float(hi)]

def benchmark():
    rows=docs()
    train=sorted([r for r in rows if r["split"]=="train"],key=lambda x:digest("train"+x["id"]))
    ev=[r for r in rows if r["split"]!="train"]
    sizes=[48,96,len(train)]
    manifest=dict(sha=SHA,python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,
                  budget=BUDGET,split={r["id"]:[r["group"],r["split"]] for r in rows},sizes=sizes)
    dump(RESULTS/"manifest.json",manifest)
    details=[];weights={};stat=[];runs={}
    for view in VIEWS:
        visible={d["id"]:read(d["s"],view) for d in rows}
        for size in sizes:
            sub=train[:size]
            df=Counter(w for r in sub for w in candidates(visible[r["id"]]))
            idf={w:math.log((size+1)/(n+1))+1 for w,n in df.items()}
            unseen=math.log(size+1)+1
            pool={r["id"]:features(visible[r["id"]],idf,unseen) for r in sub+ev}
            X=[];y=[]
            for r in sub:
                for w,xx in pool[r["id"]].items():
                    X.append(xx); y.append(int(w in r["gold"]))
            lr=LogisticRegression(C=1.0,max_iter=600,random_state=5).fit(X,y)
            weights[view+"-"+str(size)]=dict(features=dict(zip(FEATURES,lr.coef_[0].tolist())),
                intercept=float(lr.intercept_[0]),positive=sum(y),samples=len(y))
            if size==len(train):
                dump(RESULTS/f"selector-{view}.json",dict(terms=idf,unknown=unseen,**weights[view+"-"+str(size)]))
            models={"logistic":lr}
            if size==len(train):
                models["trees"]=ExtraTreesClassifier(n_estimators=80,min_samples_leaf=6,random_state=37,n_jobs=1).fit(X,y)
                models["frequency"]=None
            for model,clf in models.items():
                flat=[xx for r in ev for xx in pool[r["id"]].values()]
                preds=iter(clf.predict_proba(flat)[:,1] if clf else [x[0] for x in flat])
                for split in ("dev","test"):runs[view,size,model,split]=[]
                for d in ev:
                    feat=pool[d["id"]]; scores={w:float(next(preds)) for w in feat}
                    picks=sorted(feat,key=lambda w:(-scores[w],feat[w][1],w))[:3]
                    gold=eligible_gold(d)
                    out=dict(id=d["id"],group=d["group"],split=d["split"],model=model,view=view,
                             train_n=size,picks=picks,gold=sorted(gold),coverage=len(set(feat)&gold)/len(gold) if gold else 0,
                             **score(picks,gold))
                    details.append(out)
                    runs[view,size,model,d["split"]].append(out)
    for (view,n,model,split),arr in runs.items():
        stat.append(dict(view=view,train_n=n if model!="frequency" else 0,model=model,split=split,n=len(arr),
                    coverage=float(np.mean([r["coverage"] for r in arr])),**mean(arr)))
    tests={}
    for a,b in [("full","skim"),("full","lead"),("skim","lead")]:
        tests[f"{a} minus {b}"]=bootstrap(runs[a,len(train),"logistic","test"],runs[b,len(train),"logistic","test"])
    for m in ("frequency","trees"):
        tests["full logistic minus "+m]=bootstrap(runs["full",len(train),"logistic","test"],runs["full",len(train),m,"test"])
    dump(RESULTS/"uncertainty.json",tests)
    dump(RESULTS/"weights.json",weights)
    dump(RESULTS/"decisions.json",details)
    dump(RESULTS/"summary.json",stat)
    with (RESULTS/"metrics.csv").open("w",newline="",encoding="utf8") as h:
        w=csv.DictWriter(h,fieldnames=list(stat[0]));w.writeheader();w.writerows(stat)
    for s in stat:
        if s["split"]=="test":print(s["view"],s["train_n"],s["model"],round(s["precision"],3),round(s["hit"],3))
    print(tests)
if __name__=="__main__":benchmark()

