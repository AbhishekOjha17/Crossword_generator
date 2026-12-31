"""Seeded connected crossword construction and independent reconstruction."""
from .news import TOPICS, digest
from random import Random
from collections import Counter
from dataclasses import dataclass

@dataclass(frozen=True)
class Slot:
    e:object
    r:int
    c:int
    d:int
    def points(self):
        return [(self.r+i*self.d,self.c+i*(1-self.d)) for i in range(len(self.e.answer))]

def expand(board,slot):
    word=slot.e.answer
    dr,dc=slot.d,1-slot.d
    at=slot.points()
    if any(not (0<=r<9 and 0<=c<9) for r,c in (at[0],at[-1])):return
    if (slot.r-dr,slot.c-dc) in board or (at[-1][0]+dr,at[-1][1]+dc) in board:return
    links=0
    for (r,c),ch in zip(at,word):
        if (r,c) in board:
            val,axis=board[r,c]
            if ch!=val or axis & (1<<slot.d):return
            links+=1
        elif (r+dc,c+dr) in board or (r-dc,c-dr) in board:return
    if board and not links:return
    new=board.copy()
    for pos,ch in zip(at,word):
        new[pos]=(ch,new.get(pos,("",0))[1] | (1<<slot.d))
    return new

def layouts(entries,day,attempts=450):
    """A bounded randomized search. Every prefix is already a legal connected grid."""
    rng=Random("crossword-v1-"+day)
    if len({e.story.url for e in entries})<8:raise ValueError("Need eight distinct articles on "+day)
    by_letter={}
    for e in entries:
        for k,ch in enumerate(e.answer):by_letter.setdefault(ch,[]).append((e,k))
    solutions={}
    for step in range(attempts):
        want=step%7+1
        first=rng.choice(entries)
        slot=Slot(first,4,rng.randrange(10-len(first.answer)),0)
        board=expand({},slot);slots=[slot];used={first.story.url};fills={first.answer}
        counts=Counter([first.story.topic]); nhead=int(first.depth=="headline")
        while len(slots)<8:
            options=[]
            pivots=list(board.items());rng.shuffle(pivots)
            for (r,c),(letter,axis) in pivots:
                if axis==3:continue
                d=int(axis==1)
                choices=by_letter[letter]
                for e,k in rng.sample(choices,min(12,len(choices))):
                    if e.story.url in used or e.answer in fills:continue
                    s=Slot(e,r-k*d,c-k*(1-d),d)
                    b=expand(board,s)
                    if b is None:continue
                    prefer= (nhead<want)==(e.depth=="headline")
                    rank=(counts[e.story.topic]==0,prefer,counts[e.story.topic]<3,e.prominence+rng.random())
                    options.append((rank,s,b))
                if len(options)>=13:break
            if not options:break
            _,s,board=max(options,key=lambda x:x[0])
            slots.append(s);used.add(s.e.story.url);fills.add(s.e.answer)
            counts[s.e.story.topic]+=1;nhead+=s.e.depth=="headline"
        if len(slots)==8 and len(counts)==3 and max(counts.values())<=4:
            if any(any(w in other.e.clue.upper().split() for w in fills) for other in slots):continue
            solutions[tuple((s.e.answer,s.r,s.c,s.d) for s in slots)]=slots
    if not solutions:raise ValueError(f"No legal layout on {day} after {attempts} attempts")
    return list(solutions.values())

def publish(slots,day,pid):
    starts=sorted({(s.r,s.c) for s in slots})
    grid=[list("#"*9) for _ in range(9)]
    items=[];audit={}
    for s in sorted(slots,key=lambda s:(s.r,s.c,s.d)):
        e=s.e; label=str(starts.index((s.r,s.c))+1)+"AD"[s.d]
        for (r,c),ch in zip(s.points(),e.answer):grid[r][c]=ch
        items.append(dict(id=label,row=s.r+1,col=s.c+1,direction=["across","down"][s.d],
                          answer=e.answer,clue=e.clue,topic=e.story.topic,source=e.story.source()))
        audit[label]=dict(depth=e.depth,span=e.span,source_hash=digest(e.story.body))
    return dict(puzzle_id=pid,news_date=day,grid=["".join(row) for row in grid],words=items,plays=[]),audit

