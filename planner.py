"""Creator-side board forecasts. Python 3.10+. No imports from a model provider.
This is a separate planning tool. It never asks the official player to try a board.
Run python planner.py for ONE synthetic state update, not five news dates.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Iterable

# (Visible evidence, a live rival is ruled out by confirmed letters).
# Numbers are explicit design guesses with four pseudo-observations, not data.
PRIOR = {("supported",False):.80, ("supported",True):.85,
         ("mention",False):.40,   ("mention",True):.65,
         ("hidden",False):.20,    ("hidden",True):.35}
STRENGTH = 4
Feature = tuple[str,bool]


@dataclass(frozen=True)
class Item:
    evidence: str
    # A bit for each neighbor whose crossing would exclude a plausible
    # same-length alternative, computed offline and never shown to the player.
    helps: int = 0


@dataclass(frozen=True)
class Policy:
    # Immutable rows (feature, successes, attempts). Suitable for paired runs.
    rows: tuple = ()

    def chance(self, key: Feature) -> float:
        w, n = next(((w,n) for k,w,n in self.rows if k==key),(0,0))
        return (STRENGTH*PRIOR[key] + w) / (STRENGTH + n)

    def update(self, observed: Iterable[tuple[Feature,bool]]) -> Policy:
        wins = Counter({k:w for k,w,n in self.rows})
        total = Counter({k:n for k,w,n in self.rows})
        for key, correct in observed:
            if key not in PRIOR or type(correct) is not bool:
                raise ValueError("expected an observed feature and a Boolean")
            total[key] += 1
            wins[key] += int(correct)
        return Policy(tuple((key,wins[key],total[key]) for key in sorted(total)))


def feature(item: Item, solved: int) -> Feature:
    return item.evidence, bool(item.helps & solved)


def distinguishing_neighbors(board, links, i, rivals):
    """A deliberately coarse first feature. Excludes at least one rival.
    links[i][j] is the zero-based crossing position in i. The creator knows
    the answer. Infer rivals without seeing it, then remove the true answer.
    """
    answer = board[i][0]
    rivals = {s for s in rivals if len(s)==len(answer) and s!=answer}
    return sum(1<<j for j,pos in links[i].items() if any(s[pos]!=answer[pos] for s in rivals))


def forecast(items: tuple[Item,...], limit: int, policy: Policy,
             choose: Callable[[int,int],int]) -> tuple[float,...]:
    """Probability mass for 0..8 solves, exact only under this simplified model.

    choose(tried_bits, solved_bits) must be deterministic and use only public
    gameplay information. In the real runner share this rule with the player.
    Each clue gets one attempt. If retries are allowed, expand the state.
    """
    if len(items)!=8 or limit<1:
        raise ValueError("expected eight items and a positive limit")
    rates = {key:policy.chance(key) for key in PRIOR}

    @lru_cache(None)
    def visit(tried, solved, streak):
        if tried==255 or streak>=limit:
            return tuple(float(k==solved.bit_count()) for k in range(9))
        i = choose(tried,solved)
        if i not in range(8) or tried & (1<<i):
            raise ValueError("choice illegal or repeated")
        p = rates[feature(items[i],solved)]
        bit = 1<<i
        hit = visit(tried|bit, solved|bit, 0)
        miss = visit(tried|bit, solved, streak+1)
        return tuple(p*h + (1-p)*m for h,m in zip(hit,miss))
    return visit(0,0,0)


def utility(distributions):
    """Maximize this tuple lexicographically AFTER all editorial and grid gates."""
    if len(distributions)!=3:
        raise ValueError("need all three personas")
    bands = [d[5]+d[6] for d in distributions]
    distances = [sum(p*max(5-k,0,k-6) for k,p in enumerate(d)) for d in distributions]
    return min(bands), sum(bands)/3, -sum(distances)/3


def demo():
    import crossing_lab as lab
    # A fixed public order for the demo only. In real use sort by a stable
    # digest of clue text or use most confirmed letters with that tie-break.
    order = (0,1,5,6,7,4,2,3)
    def choose(tried, solved):
        return next(i for i in order if not tried & (1<<i))

    def describe(board, name):
        _,links,_ = lab.inspect(board)
        items = []
        for i in lab.W:
            # Manually annotated minimum evidence in these fictional stories.
            # The rivals below are obtained from a headline-only lexical probe.
            full = lab.NEWS[i][0] in lab.PERSONAS[name][0]
            evidence = ("supported" if i in (0,5,6,7) or full
                        else "mention" if i==1 else "hidden")
            headlines = [(title,"") for topic,title,body in lab.NEWS]
            rivals = lab.reader(lab.CLUES[i],"."*len(board[i][0]), headlines)
            items.append(Item(evidence,distinguishing_neighbors(board,links,i,rivals)))
        return tuple(items)

    boards = sorted(lab.alternatives(lab.BASE,1),key=lambda b:-b[1][1])
    def evaluate(state,board):
        distributions = [forecast(describe(board,n),limit,state,choose)
                         for n,(_,limit) in lab.PERSONAS.items()]
        return utility(distributions),[round(d[5]+d[6],3) for d in distributions]

    initial = Policy()
    observations = []
    # One example feedback pass on the original layout. NEVER learn from the
    # permutations in crossing_lab.report(). They all reuse the same evidence.
    for name, (_,limit) in lab.PERSONAS.items():
        items = describe(boards[0], name)
        table = lab.prepare(boards[0],name)
        trace = []
        lab.play(order,table,limit,trace)
        solved = 0
        for i,event in zip(order,trace):
            observations.append((feature(items[i],solved),event["correct"]))
            if event["correct"]:
                solved |= 1<<i
    updated = initial.update(observations)
    print("Synthetic illustration only. In-sample forecast change, no evidence of generalization.")
    for key,hits,n in updated.rows:
        print("%s, distinguishing=%s | %d/%d | %.3f -> %.3f" %
              (*key,hits,n,initial.chance(key),updated.chance(key)))
    for label,policy in [("Before",initial),("After",updated)]:
        print(label,"predicted P(5 or 6), in sports / entertainment / current affairs order")
        for mask,board in zip(["P...","..N."],boards):
            rank,probs = evaluate(policy,board)
            print(" ",mask,probs,"worst persona %.3f" % rank[0])


if __name__=="__main__":
    demo()
