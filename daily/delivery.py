"""Read-only verification of the submitted files. Public checks use the standard library."""

import argparse
import json
import re

from .news import ROOT, TOPICS, asdict, digest, keys, permitted
from .player import LIMITS, coords, guess, passages

PACKAGE = ROOT / "submission"
RESULTS = ROOT / "results"


def load(file):
    return json.loads(file.read_text(encoding="utf8"))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check_board(board):
    entries = board["words"]
    require(
        len(entries)
        == len({w["id"] for w in entries})
        == len({w["answer"] for w in entries})
        == 8,
        "Eight distinct entries required",
    )
    require(len({w["source"]["url"] for w in entries}) == 8, "Duplicate source")
    grid = board["grid"]
    require(
        len(grid) == 9 and all(re.fullmatch("[A-Z#]{9}", row) for row in grid),
        "Invalid grid",
    )
    cells = {
        (i, j): ch
        for i, row in enumerate(grid, 1)
        for j, ch in enumerate(row, 1)
        if ch != "#"
    }
    runs = {}
    starts = 0
    for r, c in cells:
        axes = [
            (dr, dc, name)
            for dr, dc, name in ((0, 1, "across"), (1, 0, "down"))
            if (r - dr, c - dc) not in cells and (r + dr, c + dc) in cells
        ]
        if axes:
            starts += 1
        for dr, dc, name in axes:
            i, j = r, c
            word = ""
            while (i, j) in cells:
                word += cells[i, j]
                i += dr
                j += dc
            runs[str(starts) + name[0].upper()] = (r, c, name, word)
    require(
        runs
        == {
            w["id"]: (w["row"], w["col"], w["direction"], w["answer"]) for w in entries
        },
        "Grid and word list disagree",
    )
    reached = set(coords(entries[0]))
    for _ in entries:
        for w in entries:
            if reached.intersection(coords(w)):
                reached.update(coords(w))
    require(reached == set(cells), "Disconnected grid or stray letter")
    for w in entries:
        s = w["source"]
        require(
            w["topic"] in TOPICS
            and s["published_date"] == board["news_date"]
            and s["title"]
            and s["url"].startswith("https://www.theguardian.com/"),
            "Bad source",
        )
        require(
            len(w["answer"]) >= 3
            and w["clue"].count("___") == 1
            and w["answer"] not in re.sub("[^A-Z]", "", w["clue"].upper()),
            "Invalid clue",
        )


def recount(board):
    require(
        [p["persona"] for p in board["plays"]] == list(LIMITS),
        "Missing or reordered persona",
    )
    totals = []
    for play in board["plays"]:
        limit = LIMITS[play["persona"]]
        pending = list(board["words"])
        known = {}
        hits = 0
        misses = 0
        for action in play["attempts"]:
            require(pending and misses < limit, "Played past stop")
            w = max(pending, key=lambda item: sum(c in known for c in coords(item)))
            require(w["id"] == action["word"], "Unexpected attempt order")
            pending.remove(w)
            g = action["guess"]
            mask = "".join(known.get(c, ".") for c in coords(w))
            require(
                not g or (re.fullmatch("[A-Z]+", g) and re.fullmatch(mask, g)),
                "Guess conflicts with known letters",
            )
            if g == w["answer"]:
                known.update(zip(coords(w), g))
                hits += 1
                misses = 0
            else:
                misses += 1
        require(
            (not pending or misses == limit)
            and play["gave_up"] is (misses == limit)
            and hits == play["words_solved"],
            "Invalid totals or stop",
        )
        totals.append(hits)
    return totals


def audit():
    log = [
        json.loads(s)
        for s in (PACKAGE / "improvement.jsonl").read_text(encoding="utf8").splitlines()
    ]
    plan = load(RESULTS / "holdout-plan.json")
    comparison = load(RESULTS / "final-comparison.json")
    rows = load(RESULTS / "final-summary.json")
    require(
        len(log) == 5
        and log == load(RESULTS / "recent-learning.json")
        and digest(log) == plan["learning_digest"],
        "Learning log mismatch",
    )
    require(
        comparison["plan_digest"] == digest(plan) and plan["limits"] == LIMITS,
        "Plan mismatch",
    )
    require(
        len(rows) == len(plan["final_dates"]) == len(comparison["days"]) == 3,
        "Wrong date count",
    )
    totals = {arm: 0 for arm in (plan["primary"], *plan["controls"])}
    boards = []
    for i, (day, row, line) in enumerate(
        zip(plan["final_dates"], rows, comparison["days"], strict=True), 1
    ):
        pid = f"final-{i}"
        board = load(PACKAGE / (pid + ".json"))
        require(
            board["puzzle_id"] == pid
            and day == board["news_date"] == row["day"] == line["day"],
            "Wrong puzzle or date",
        )
        require(
            row["before"] == row["after"] == plan["policy"]
            and row["decision"] == "Freeze",
            "Policy changed",
        )
        check_board(board)
        scores = recount(board)
        require(
            scores == row["scores"] == line["scores"][plan["primary"]]
            and row["baseline"] == line["scores"]["editorial"],
            "Run and submitted scores disagree",
        )
        require(set(line["scores"]) == set(totals), "Unexpected arm")
        for arm, result in line["scores"].items():
            require(
                len(result) == 3
                and all(type(x) is int and 0 <= x <= 8 for x in result),
                "Invalid scores",
            )
            totals[arm] += int(all(5 <= x <= 6 for x in result))
        boards.append(board)
    require(totals == comparison["days_in_band"], "Comparison mismatch")
    return boards, totals


def local(boards):
    from . import engine, locked
    from .recent import read_day

    train = locked.verify_local(locked.validate_public())
    seen = set()
    records = load(RESULTS / "final-summary.json")
    for b, r in zip(boards, records, strict=True):
        day = b["news_date"]
        locked.check_dates(day)
        stories = read_day(day, seen)
        require(
            not keys(stories) & train
            and digest([asdict(s) for s in stories]) == r["snapshot"],
            "Changed or overlapping articles",
        )
        original = engine.RUN / "final" / "puzzles" / (b["puzzle_id"] + ".json")
        require(
            original.read_bytes() == (PACKAGE / original.name).read_bytes(),
            "Export was modified",
        )
        engine.verify(b, stories)
    require(
        (locked.LEARN / "improvement.jsonl").read_bytes()
        == (PACKAGE / "improvement.jsonl").read_bytes(),
        "Log was modified",
    )


def york_probe(board):
    """Post-run diagnostic on a copy of the entertainment reader's allowed view."""
    from .recent import read_day

    view = permitted(read_day(board["news_date"], set()), "entertainment_fan")
    clue = next(w["clue"] for w in board["words"] if w["id"] == "2D")
    edited = [(title, re.sub(r"(?i)\byork\b", "", body)) for title, body in view]
    return [
        guess(clue, mask, passages(text))
        for text, mask in ((view, "Y..."), (view, "...."), (edited, "Y..."))
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--local",
        action="store_true",
        help="Replay from original private snapshots and check article evidence",
    )
    args = parser.parse_args()
    boards, totals = audit()
    for b in boards:
        print(b["puzzle_id"], b["news_date"], recount(b))
    print("All-persona days in range", totals)
    if args.local:
        local(boards)
        print("Original files, dates, evidence and all plays verified.")
        print(
            "2D with Y, without Y, then without YORK in entertainment bodies",
            york_probe(boards[0]),
        )
