"""Paired crossword experiment, Python 3.10+, no packages, keys, or network.
Run: python crossing_lab.py
     python crossing_lab.py --json experiment.json
All stories are invented test inputs. Never submit them as dated news.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

# The player has no board key in its function inputs. In a live system isolate
# the key in a separate process. This small fixture runs in a single process.
NEWS = (
    ("Sports", "Pandya returns for the coastal cup", "Pandya will captain the visitors."),
    ("Tech", "Puri and Pune shortlisted for robotics final", "Pune won the bid to host the robotics final."),
    ("Tech", "Lunar rover completes a field trial", "Atlas is the name of the lunar rover."),
    ("Politics", "State wins a coastal energy award", "Kerala received the coastal energy award."),
    ("Entertainment", "Festival adds a five-person panel", "Jury is the official name of the festival panel."),
    ("Entertainment", "Oscar winner opens a film museum", "Oscar winner opens the film museum in May."),
    ("Business", "Repo rate stays steady at policy meeting", "Repo rate will stay steady until July."),
    ("Business", "Metro expansion gets a green bond", "Metro expansion will use green bond proceeds."),
)
# Neutral stable indices keep the same conceptual clue order across layouts.
# Actual crossword IDs are recomputed below, including shared start numbers.
CLUES = (
    "Who returns for the coastal cup?",
    "Which city won the bid to host the robotics final?",
    "What is the name of the lunar rover?",
    "Which state received the coastal energy award?",
    "Official name of the festival panel?",
    "Which prize did the film museum opener win?",
    "Which rate stayed steady at the policy meeting?",
    "Which expansion gets a green bond?",
)
PERSONAS = {
    "Sports": ({"Sports"}, 3),
    "Entertainment": ({"Entertainment"}, 4),
    "Current affairs": ({"Politics", "Business", "Tech"}, 6),
}
# (answer, one-based row, one-based column, direction). Author-only.
BASE = (
    ("PANDYA", 4, 2, "A"), ("PUNE", 4, 2, "D"), ("ATLAS", 4, 7, "D"),
    ("KERALA", 7, 4, "A"), ("JURY", 1, 6, "D"), ("OSCAR", 4, 9, "D"),
    ("REPO", 6, 5, "D"), ("METRO", 9, 1, "A"),
)
W = tuple(range(8))


def cells(item):
    word, r, c, axis = item
    return [(r+i*(axis=="D"), c+i*(axis=="A")) for i in range(len(word))]


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def inspect(board):
    """Rebuild maximal runs and check connectivity independently of placement."""
    require(len(board) == len({p[0] for p in board}) == 8, "need eight unique words")
    grid, owners = {}, defaultdict(list)
    for i, item in enumerate(board):
        word, _, _, axis = item
        require(re.fullmatch("[A-Z]{3,9}", word) and axis in ("A","D"), "bad entry")
        for k, (pt, a) in enumerate(zip(cells(item), word)):
            require(min(pt) >= 1 and max(pt) <= 9 and grid.get(pt,a) == a, "bounds/conflict")
            grid[pt] = a
            owners[pt].append((i,k))
    runs = set()
    for r, c in grid:
        for dr, dc, d in ((1,0,"D"), (0,1,"A")):
            if (r-dr,c-dc) in grid:
                continue
            x, y, s = r, c, ""
            while (x,y) in grid:
                s += grid[x,y]
                x, y = x+dr, y+dc
            if len(s)>1:
                runs.add((s,r,c,d))
    require(runs == set(board), "unlisted or missing run")
    links = [dict() for _ in board]
    for entries in owners.values():
        if len(entries) > 1:
            (i,a),(j,b) = entries
            require(board[i][3]!=board[j][3], "parallel overlap")
            links[i][j], links[j][i] = a, b
    reached = {0}
    for _ in W:
        reached |= {j for i in reached for j in links[i]}
    require(len(reached) == 8, "disconnected")
    starts = sorted({item[1:3] for item in board})
    ids = [str(starts.index(p[1:3])+1)+p[3] for p in board]
    rows = ["".join(grid.get((r,c),"#") for c in range(1,10)) for r in range(1,10)]
    return rows, links, ids


def alternatives(board, i):
    """Move one entry. Preserve direction, every edge, and the seven other entries."""
    _, old, _ = inspect(board)
    word, _, _, axis = board[i]
    for r in range(1,10):
        for c in range(1,10):
            trial = board[:i] + ((word,r,c,axis),) + board[i+1:]
            try:
                _, new, _ = inspect(trial)
            except ValueError:
                continue
            if all(a.keys()==b.keys() for a,b in zip(old,new)):
                yield trial


def visible(name, news=NEWS):
    full, _ = PERSONAS[name]
    return [(title, body if topic in full else "") for topic,title,body in news]


def tokens(s):
    return re.findall("[a-z]+",s.lower())


def reader(clue, mask, view):
    """Deliberately tiny lexical probe. No clue-to-source map or supplied choices.
    Rank by shared non-stopwords. Prefer capitalized tokens from the body,
    then headline, in reading order. A tie is resolved by first mention.
    This heuristic is designed to isolate an effect, not to mimic people.
    """
    terms = set(tokens(clue)) - set("a the an for is of at to in did who which what".split())
    def overlap(doc):
        return len(terms.intersection(tokens(" ".join(doc))))
    title, body = max(view, key=overlap)
    if not overlap((title,body)):
        return ()
    options = re.findall(r"\b[A-Z][a-z]+\b",body+" "+title)
    return tuple(dict.fromkeys(t.upper() for t in options if re.fullmatch(mask,t.upper())))


def prepare(board, name, news=NEWS):
    """Cache guesses for each clue and solved subset. Only confirmed letters flow in."""
    rows, links, ids = inspect(board)
    view = visible(name, news)
    table = {}
    for i in W:
        for solved in range(256):
            if solved & (1<<i):
                continue
            mask = ["."]*len(board[i][0])
            for j,pos in links[i].items():
                if solved & (1<<j):
                    mask[pos] = board[j][0][links[j][i]]
            pattern = "".join(mask)
            options = reader(CLUES[i], pattern, view)
            guess = options[0] if options else ""
            table[i,solved] = (pattern,options,guess,guess==board[i][0],ids[i])
    return table


def play(order, table, limit, trace=None):
    solved = misses = 0
    for i in order:
        mask, opts, guess, hit, label = table[i,solved]
        if hit:
            solved |= 1<<i
            misses = 0
        else:
            misses += 1
        if trace is not None:
            trace.append(dict(id=label, clue=CLUES[i], mask=mask, candidates=opts,
                              guess=guess, correct=hit, streak=misses))
        if misses == limit:
            break
    return solved.bit_count(), misses == limit


def band(n):
    return 5 <= n <= 6


def sweep(tables, limit):
    # Each order is a paired intervention. These are not independent news dates.
    totals = [Counter(),Counter()]
    changes = Counter()
    for order in permutations(W):
        scores = []
        for t, counts in zip(tables,totals):
            score, quit_early = play(order,t,limit)
            scores.append(score)
            counts["orders"] += 1
            counts["in_band"] += int(band(score))
            counts["hit_limit"] += int(quit_early)
            counts["sum"] += score
        changes[scores[1]-scores[0]] += 1
    return [{"mean":s["sum"]/s["orders"],"band_count":s["in_band"],
             "limit_count":s["hit_limit"],"orders":s["orders"]} for s in totals],dict(changes)


def report():
    boards = sorted(alternatives(BASE,1),key=lambda b:-b[1][1])
    require(len(boards)==2 and boards[0]==BASE, "unexpected paired fixture")
    result = {"scope":"Synthetic controlled test only. No real news, learning or human data.",
              "layouts":[], "personas":{}}
    for b in boards:
        rows, links, ids = inspect(b)
        result["layouts"].append(dict(rows=rows, entries=[
            dict(id=ids[i],answer=w,row=r,col=c,axis=d,clue=CLUES[i],
                 crosses=[b[j][0] for j in sorted(links[i])])
            for i,(w,r,c,d) in enumerate(b)]))
    # Order fixed by semantic clue, not by the shifting printed numbers.
    example = (0,1,5,6,7,4,2,3)
    for name,(_,limit) in PERSONAS.items():
        tables = [prepare(b,name) for b in boards]
        summaries, changes = sweep(tables,limit)
        examples = []
        for table in tables:
            trace = []
            count, stopped = play(example,table,limit,trace)
            examples.append(dict(count=count,hit_limit=stopped,trace=trace))
        result["personas"][name] = dict(limit=limit, stats=summaries, score_delta_counts=changes,
                                         example=examples)
    # Sensitivity check: equivalent facts, reversed order of mention.
    reordered = tuple((topic,title.replace("Puri and Pune","Pune and Puri"),body)
                      for topic,title,body in NEWS)
    control = [prepare(b,"Sports",reordered) for b in boards]
    stats, changes = sweep(control,PERSONAS["Sports"][1])
    result["first_mention_control"] = dict(stats=stats,score_delta_counts=changes)
    # Find the first concrete example at the largest positive paired delta.
    tables = [prepare(b,"Sports") for b in boards]
    limit = PERSONAS["Sports"][1]
    largest = max(result["personas"]["Sports"]["score_delta_counts"])
    for order in permutations(W):
        if play(order,tables[1],limit)[0]-play(order,tables[0],limit)[0] == largest:
            traces = [[],[]]
            for t, trace in zip(tables,traces):
                play(order,t,limit,trace)
            result["extreme_example"] = dict(order=order, delta=largest, traces=traces)
            break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",type=Path,help="Write layouts, counts and example traces")
    args = parser.parse_args()
    data = report()
    print(data["scope"])
    print("P... vs ..N.  (four-letter masks below)")
    for left,right in zip(*(x["rows"] for x in data["layouts"])):
        print(left,"    ",right)
    print("All 8! orders, one try per clue. Each pair uses the same semantic order.")
    for name, result in data["personas"].items():
        print(name)
        for x,t in zip(result["stats"],result["example"]):
            print("  %s   mean %.3f   target %d/%d   hit miss limit %d   example %d/8" %
                  (t["trace"][1]["mask"],x["mean"],x["band_count"],x["orders"],x["limit_count"],t["count"]))
        print("  Paired score delta counts",result["score_delta_counts"])
    print("Sports control, swap first mention in the headline.")
    print("  Paired score delta counts",data["first_mention_control"]["score_delta_counts"])
    print("Largest sports change, selected for illustration only:")
    for trace in data["extreme_example"]["traces"]:
        print("  ", " > ".join((t["guess"] or "pass")+("+" if t["correct"] else "-") for t in trace))
    if args.json:
        args.json.write_text(json.dumps(data,indent=2)+"\n", encoding="utf-8")


if __name__=="__main__":
    main()

