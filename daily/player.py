"""A deterministic retrieval player. The guessing function cannot see creator metadata."""
import re
from collections import Counter
from math import log
from .news import TOPICS,permitted,words
LIMITS=dict(zip((x+"_fan" for x in TOPICS),(3,4,6)))

def passages(view,mode="full"):
    """Apply any research reduction only after the permission filter."""
    if mode not in ("full","lead","skim"):raise ValueError(mode)
    docs=[]
    for title,body in view:
        lines=[l.strip() for l in re.split(r'(?<=[.!?])\s+|\n+',body) if l.strip()]
        if mode!="full":
            if mode=="skim":
                lines=sorted(enumerate(lines),key=lambda p:(p[0]!=0,-sum(w.istitle() or w.isdigit() for w in p[1].split())/(len(p[1].split())+8)**.5,p[0]))
                lines=[s for _,s in lines]
            remaining=100; selected=[]
            for line in lines:
                if remaining<=0:break
                part=line.split()[:remaining];remaining-=len(part);selected.append(" ".join(part))
            lines=selected
        for text in [title]+lines:
            seq=words(text)
            if seq:docs.append((seq,set(seq)))
    counts=Counter(w for _,seen in docs for w in seen)
    return docs,{w:log((1+len(docs))/(1+n))+1 for w,n in counts.items()}

def guess(clue,mask,index):
    """Retrieve best matching sentence, then rank candidates by neighboring context."""
    docs,idf=index
    left,_,right=clue.partition("___")
    before,after=words(left),words(right)
    query=set(before+after)
    pattern=re.compile(mask)
    best=0; pick=""
    target=sum(idf.get(t,5) for t in query)
    for seq,seen in docs:
        shared=query & seen
        if len(shared)<2:continue
        sim=sum(idf[t] for t in shared)/max(1,target)
        if sim<.20:continue
        for i,w in enumerate(seq):
            if w in query or not pattern.fullmatch(w):continue
            adjacent=int(bool(before and i and seq[i-1]==before[-1]))+int(bool(after and i+1<len(seq) and seq[i+1]==after[0]))
            score=sim+.26*adjacent
            if score>best:best=score;pick=w
    return pick

def coords(w):
    return [(w["row"]+(w["direction"]=="down")*i,w["col"]+(w["direction"]=="across")*i)
            for i in range(len(w["answer"]))]

def play(puzzle,stories,persona,mode="full",letters=True,chooser=guess):
    index=passages(permitted(stories,persona),mode)
    known={}; attempts=[];trace=[];streak=solved=0
    pending=list(puzzle["words"])
    while pending:
        # Public order depends on confirmed cells and printed ID, never answer scores.
        w=max(pending,key=lambda x:sum(k in known for k in coords(x)))
        pending.remove(w)
        cells=coords(w)
        mask="".join(known.get(k,".") if letters else "." for k in cells)
        g=chooser(w["clue"],mask,index)
        ok=g==w["answer"]
        if ok:
            solved+=1;streak=0;known.update(zip(cells,g))
        else:streak+=1
        attempts.append(dict(word=w["id"],guess=g))
        trace.append(dict(**attempts[-1],mask=mask,correct=ok,streak=streak))
        if streak>=LIMITS[persona]:break
    return dict(persona=persona,attempts=attempts,words_solved=solved,gave_up=streak>=LIMITS[persona]),trace

def replay(puzzle,stories,mode="full",letters=True):
    logs=[];traces={}
    for who in LIMITS:
        result,traces[who]=play(puzzle,stories,who,mode,letters)
        logs.append(result)
    return logs,traces

