"""Reorder the first attempt only. Measure immediate effects and complete paths separately."""

import argparse
import csv
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from math import comb

from .atlas import render
from .contrast import panel, simulate
from .news import ROOT, permitted, save, words
from .opening import METRICS, RULES, Search, graph
from .player import LIMITS, coords
from .readers import build_reader, observe

READERS = ("full", "original", "lead", "skim", "headlines")


def attribution(clue, answer, mask, owners, predict):
    """Hold the attempt fixed. Evaluate every subset of its previously earned letters."""
    support = [i for i, ch in enumerate(mask) if ch != "."]

    def guess(positions):
        return predict(
            clue, "".join(ch if i in positions else "." for i, ch in enumerate(mask))
        )

    guesses = {
        subset: guess(subset)
        for n in range(len(support) + 1)
        for subset in combinations(support, n)
    }
    base = guesses[()]
    value = {k: int(g == answer) for k, g in guesses.items()}
    delta = value[tuple(support)] - value[()]
    credits = {}
    k = len(support)
    for i in support:
        # Average marginal change over every ordering of the k available cells.
        credits[owners[i]] = round(
            sum(
                (value[tuple(sorted(sub + (i,)))] - v) / (k * comb(k - 1, len(sub)))
                for sub, v in value.items()
                if i not in sub
            ),
            6,
        )
    return dict(blank=base, delta=delta, credit=credits)


def vocabulary(stories, who, reader):
    mode = reader if reader in {"lead", "skim", "headlines"} else "full"
    return {
        t
        for title, body in observe(permitted(stories, who), mode)
        for t in words(title + " " + body)
    }


def run_path(board, who, predict, field, start, visible):
    by_id = {w["id"]: w for w in board["words"]}
    first = by_id[start]
    # simulate removes this entry immediately. Remaining ties retain printed order.
    ordered = {"words": [first] + [w for w in board["words"] if w["id"] != start]}
    played = simulate(ordered, who, predict, field, True)
    suppressed = simulate(ordered, who, predict, field, False)
    trace = played["trace"]
    sources = {}
    for event in trace:
        w = by_id[event["id"]]
        owners = {i: sources[c] for i, c in enumerate(coords(w)) if c in sources}
        event.update(attribution(w[field], w["answer"], event["mask"], owners, predict))
        if event["correct"]:
            event["outcome"] = "rescued" if event["delta"] else "independent"
        elif w["answer"] not in visible:
            event["outcome"] = "absent"
        else:
            event["outcome"] = "pass" if not event["guess"] else "competing"
        if event["correct"]:
            for c in coords(w):
                sources[c] = w["id"]
    return dict(
        first=trace[0]["correct"],
        through_three=sum(e["correct"] for e in trace[:3]),
        in_band=5 <= played["solved"] <= 6,
        finished=len(trace) == 8,
        unseen=8 - len(trace),
        rescues=sum(e["delta"] > 0 for e in trace),
        harmed=sum(e["delta"] < 0 for e in trace),
        no_letters=suppressed["solved"],
        **played,
    )


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(log):
    groups = defaultdict(list)
    for row in log:
        groups[row["reader"], row["style"], row["rule"]].append(row)
    result = []
    for (reader, style, rule), rows in groups.items():
        ref = groups[reader, style, "printed"]
        pairs = list(zip(rows, ref, strict=True))
        if any((a["day"], a["persona"]) != (b["day"], b["persona"]) for a, b in pairs):
            raise ValueError("Unpaired observations")
        totals = {
            k: sum(r[k] for r in rows)
            for k in (
                *METRICS,
                "solved",
                "gave_up",
                "unseen",
                "rescues",
                "harmed",
                "no_letters",
                "independent",
                "absent",
                "competing",
                "pass",
            )
        }
        dates = {r["day"] for r in rows}
        result.append(
            dict(
                reader=reader,
                style=style,
                rule=rule,
                sessions=len(rows),
                **totals,
                days_in_band=sum(
                    all(r["in_band"] for r in rows if r["day"] == d) for d in dates
                ),
                changed=sum(a["start"] != b["start"] for a, b in pairs),
                first_gained=sum(a["first"] and not b["first"] for a, b in pairs),
                first_lost=sum(b["first"] and not a["first"] for a, b in pairs),
                better_total=sum(a["solved"] > b["solved"] for a, b in pairs),
                worse_total=sum(a["solved"] < b["solved"] for a, b in pairs),
            )
        )
    return result


def run(vectors=None):
    search = Search()
    readers = READERS + (("semantic",) if vectors else ())
    decisions = []
    log = []
    data = []
    for day, stories, board in panel():
        action = search.decide(day, graph(board))
        paths = {}
        for name in readers:
            for who in LIMITS:
                predict = lru_cache(maxsize=None)(
                    build_reader(stories, who, name, vectors)
                )
                visible = vocabulary(stories, who, name)
                for style in ("rewrite", "clue"):
                    group = paths.setdefault(name, {}).setdefault(style, {})
                    paths_by_start = group[who] = {
                        w["id"]: run_path(board, who, predict, style, w["id"], visible)
                        for w in board["words"]
                    }
                    for rule, start in action["picks"][who].items():
                        row = {
                            k: int(v)
                            for k, v in paths_by_start[start].items()
                            if k != "trace"
                        }
                        trace = paths_by_start[start]["trace"]
                        for kind in ("independent", "absent", "competing", "pass"):
                            row[kind] = sum(e["outcome"] == kind for e in trace)
                        log.append(
                            dict(
                                day=day,
                                persona=who,
                                reader=name,
                                style=style,
                                rule=rule,
                                start=start,
                                **row,
                            )
                        )
        action["feedback"] = search.update(action, paths["full"]["rewrite"])
        decisions.append(action)
        entries = [
            {
                k: w[k]
                for k in (
                    "id",
                    "answer",
                    "row",
                    "col",
                    "direction",
                    "topic",
                    "clue",
                    "rewrite",
                )
            }
            for w in board["words"]
        ]
        data.append(dict(action=action, paths=paths, entries=entries))
        print(
            day,
            action["rule"],
            [a["adaptive"] for a in action["picks"].values()],
            flush=True,
        )
    out = ROOT / "results"
    private = ROOT / "private" / "routes"
    out.mkdir(exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    tag = "routes-minilm" if vectors else "routes"
    summary = summarize(log)
    write_csv(out / (tag + ".csv"), summary)
    write_csv(private / (tag + "-sessions.csv"), log)
    save(
        out / "opening-decisions.json",
        dict(metrics=METRICS, rules=RULES, rounds=decisions),
    )
    save(private / (tag + ".json"), data)
    sweep = []
    for item in data:
        for reader, styles in item["paths"].items():
            for style, personas in styles.items():
                for persona, paths in personas.items():
                    scores = [r["solved"] for r in paths.values()]
                    sweep.append(
                        dict(
                            day=item["action"]["day"],
                            reader=reader,
                            style=style,
                            persona=persona,
                            min_solved=min(scores),
                            max_solved=max(scores),
                            starts_hitting_target=sum(
                                r["in_band"] for r in paths.values()
                            ),
                            first_correct=sum(r["first"] for r in paths.values()),
                            early_stops=sum(not r["finished"] for r in paths.values()),
                        )
                    )
    write_csv(out / (tag + "-sweep.csv"), sweep)
    render(out / "opening-replay.html" if vectors else private / "index.html", data)
    return data, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--minilm", action="store_true")
    args = parser.parse_args()
    vectors = None
    if args.minilm:
        from .semantic import embed

        vectors = embed()
    run(vectors)
