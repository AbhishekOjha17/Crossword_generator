"""Development-only paired clue study. Reading and matching never update the creator."""

import csv
import json
import re
from collections import Counter
from pathlib import Path

from .engine import RUN
from .lab import render_lab
from .news import ROOT, asdict, digest, save
from .player import LIMITS, coords
from .readers import build_reader
from .recent import TRAIN, read_day

CLUES = Path(__file__).with_suffix(".json")
PRIVATE = ROOT / "private" / "contrast"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def panel():
    """Fail closed on a changed board. Do not open any submission-date files."""
    lock = load(CLUES.with_name("contrast-lock.json"))
    clues = load(CLUES)
    records = load(RUN / "learn" / "summary.json")
    if (
        list(lock) != TRAIN
        or list(clues) != TRAIN
        or [r["day"] for r in records] != TRAIN
    ):
        raise ValueError("Only the five approved development dates are allowed")
    seen = set()
    for i, day in enumerate(TRAIN, 1):
        board = load(RUN / "learn" / "puzzles" / f"round-{i}.json")
        stories = read_day(day, seen)
        if (
            not digest([asdict(s) for s in stories])
            == records[i - 1]["snapshot"]
            == lock[day]["snapshot"]
        ):
            raise ValueError(
                "The news snapshot differs from the locked development sample"
            )
        if board["news_date"] != day or {w["answer"] for w in board["words"]} != set(
            clues[day]
        ):
            raise ValueError(
                "The development board changed. Review the contrast fixture."
            )
        sources = {s.url: s for s in stories}
        if len(board["words"]) != 8:
            raise ValueError("Need exactly eight entries")
        for w in board["words"]:
            story = sources[w["source"]["url"]]
            if (
                w["clue"].replace("___", w["answer"]).lower()
                not in (story.title + "\n" + story.body).lower()
            ):
                raise ValueError("Original gap has lost its evidence")
            alt = clues[day][w["answer"]]
            if w["answer"] in re.sub("[^A-Z]", "", alt.upper()) or "___" in alt:
                raise ValueError("Answer leaked or gap left in rewritten clue")
            w["rewrite"] = alt
        if digest(board) != lock[day]["board_with_rewrites"]:
            raise ValueError(
                "Board, play log or rewrites differ from locked development sample"
            )
        yield day, stories, board


def crossing_masks(entries):
    """Take the earliest crossed cell along the target. Never search for the best gain."""
    counts = Counter(p for w in entries for p in coords(w))
    for w in entries:
        cells = coords(w)
        j = next(i for i, cell in enumerate(cells) if counts[cell] == 2)
        hidden = "." * len(cells)
        yield w, hidden, hidden[:j] + w["answer"][j] + hidden[j + 1 :]


def simulate(board, who, reader, field, letters):
    solved = set()
    known = {}
    pending = list(board["words"])
    misses = 0
    trace = []
    while pending and misses < LIMITS[who]:
        w = max(pending, key=lambda q: sum(k in known for k in coords(q)))
        pending.remove(w)
        cells = coords(w)
        mask = "".join(known.get(c, ".") if letters else "." for c in cells)
        response = reader(w[field], mask)
        correct = response == w["answer"]
        if correct:
            solved.add(w["id"])
            known.update(zip(cells, response))
            misses = 0
        else:
            misses += 1
        trace.append(
            dict(id=w["id"], guess=response, correct=correct, mask=mask, streak=misses)
        )
    return dict(solved=len(solved), gave_up=misses == LIMITS[who], trace=trace)


def compare(tests):
    """Keep both directions of every change, paired by clue and reader persona."""

    def index(reader):
        return {
            (r["day"], r["id"], r["persona"]): r["correct"]
            for r in tests
            if r["reader"] == reader and r["style"] == "rewrite"
        }

    for base, other in (("original", "full"), ("lead", "skim"), ("full", "semantic")):
        a, b = index(base), index(other)
        if not b:
            continue
        if a.keys() != b.keys():
            raise ValueError("Mismatched paired observations")
        counts = Counter((a[k], b[k]) for k in a)
        yield dict(
            base=base,
            other=other,
            both_correct=counts[True, True],
            gained=counts[False, True],
            lost=counts[True, False],
            both_wrong=counts[False, False],
            dates_changed=len({k[0] for k in a if a[k] != b[k]}),
        )


def run(vectors=None):
    readers = ["original", "full", "lead", "skim", "headlines"]
    if vectors is not None:
        readers.append("semantic")
    tests = []
    sessions = []
    for day, stories, board in panel():
        for who in LIMITS:
            for name in readers:
                predict = build_reader(stories, who, name, vectors)
                for field in ("clue", "rewrite"):
                    group = dict(day=day, persona=who, reader=name, style=field)
                    for letters in (False, True):
                        s = simulate(board, who, predict, field, letters)
                        sessions.append(dict(**group, letters=letters, **s))
                    for w, blank, one in crossing_masks(board["words"]):
                        a = predict(w[field], blank)
                        b = predict(w[field], one)
                        tests.append(
                            dict(
                                **group,
                                id=w["id"],
                                plain=a,
                                crossed=b,
                                mask=one,
                                correct=a == w["answer"],
                                assisted=b == w["answer"],
                            )
                        )
    folder = PRIVATE / ("minilm" if vectors is not None else "base")
    save(folder / "probes.json", tests)
    save(folder / "sessions.json", sessions)
    summary = []
    for name in readers:
        for field in ("clue", "rewrite"):

            def subset(rows):
                return [r for r in rows if r["style"] == field and r["reader"] == name]

            s = subset(sessions)
            t = subset(tests)
            actual = [r for r in s if r["letters"]]
            suppressed = [r for r in s if not r["letters"]]
            dates = {d: [r["solved"] for r in actual if r["day"] == d] for d in TRAIN}
            summary.append(
                dict(
                    reader=name,
                    style=field,
                    probes=len(t),
                    unassisted=sum(r["correct"] for r in t),
                    one_letter=sum(r["assisted"] for r in t),
                    helped=sum(not r["correct"] and r["assisted"] for r in t),
                    harmed=sum(r["correct"] and not r["assisted"] for r in t),
                    solved=sum(r["solved"] for r in actual),
                    without_letters=sum(r["solved"] for r in suppressed),
                    in_band=sum(5 <= r["solved"] <= 6 for r in actual),
                    stopped=sum(r["gave_up"] for r in actual),
                    days_in_band=sum(
                        all(5 <= n <= 6 for n in row) for row in dates.values()
                    ),
                    unseen=sum(8 - len(r["trace"]) for r in actual),
                )
            )
    out = (
        ROOT
        / "results"
        / ("clue-minilm.csv" if vectors is not None else "clue-contrast.csv")
    )
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    if vectors is not None:
        pairs = list(compare(tests))
        with (out.parent / "clue-pairs.csv").open(
            "w", encoding="utf8", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=list(pairs[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(pairs)
    render_lab(folder, panel(), tests, summary)
    print(out.read_text(encoding="utf8"))
    return summary


if __name__ == "__main__":
    run()
