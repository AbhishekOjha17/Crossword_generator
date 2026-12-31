"""Development research only. Rebuild aggregate outcome data from the locked training cache."""

import json
from dataclasses import asdict
from functools import lru_cache

from .ablation import (
    DATES,
    OUT,
    VIEWS,
    Design,
    analyze,
    csv_text,
    features,
    plan,
    prediction_errors,
    verify,
    visibility_diagnostic,
)
from .contrast import simulate
from .engine import BASE, board_key, select, update
from .engine import verify as verify_puzzle
from .grid import layouts, publish
from .news import TOPICS, digest, extract
from .player import LIMITS, replay
from .readers import build_reader
from .recent import FINAL, TRAIN, read_day


def design(day, index, slots):
    mix, merit = features(slots)
    return Design(day, index, board_key(slots), mix, merit)


def rebuild():
    records = json.loads((OUT / "recent-learning.json").read_text(encoding="utf8"))
    if (
        tuple(TRAIN) != DATES
        or set(DATES) & set(FINAL)
        or tuple(r["day"] for r in records) != DATES
    ):
        raise ValueError("Expected development dates only")
    if tuple(t[0].upper() for t in TOPICS) != tuple("SEC"):
        raise ValueError("Topic order changed")
    pools = {}
    outcomes = {}
    seen = set()
    history = []
    for r in records:
        day = r["day"]
        stories = read_day(day, seen)
        if digest([asdict(s) for s in stories]) != r["snapshot"]:
            raise ValueError("Different news snapshot")
        choices = layouts(extract(stories), day)
        pool = pools[day] = [design(day, i, s) for i, s in enumerate(choices)]
        picks = plan(pool, history)
        prior = history[-1]["after"] if history else BASE
        first = history[0]["after"] if history else BASE
        for arm, state in (
            ("editorial", BASE),
            ("first_update", first),
            ("adaptive", prior),
        ):
            if picks[arm].board != board_key(select(choices, state)):
                raise ValueError("Ranker mismatch")
        # Finish every decision for this day before playing any candidate.
        for d in set(picks.values()):
            board, audit = publish(choices[d.index], day, "audit")
            board["plays"], trace = replay(board, stories)
            verify_puzzle(board, stories)
            if (
                d == picks["adaptive"]
                and update(prior, board, audit, trace) != r["after"]
            ):
                raise ValueError("Could not replay the recorded update")
        readers = {
            view: [
                lru_cache(maxsize=None)(
                    build_reader(stories, who, "full" if view == "context" else view)
                )
                for who in LIMITS
            ]
            for view in VIEWS
        }
        for d, slots in zip(pool, choices, strict=True):
            board, _ = publish(slots, day, "audit")
            scores = {}
            for view, players in readers.items():
                scores[view] = "/".join(
                    str(simulate(board, who, player, "clue", True)["solved"])
                    for who, player in zip(LIMITS, players, strict=True)
                )
            outcomes[day, d.board] = dict(day=day, board=d.board, **scores)
        history.append(r)
        print(day, len(pool), "candidates", flush=True)
    rows, summary = analyze(records, pools, outcomes)
    exports = {
        "board-designs": [asdict(d) for pool in pools.values() for d in pool],
        "board-scores": list(outcomes.values()),
        "creator-choices": rows,
        "creator-controls": summary,
        "creator-forecasts": prediction_errors(records, pools, outcomes),
        "visibility-check": visibility_diagnostic(pools, outcomes),
    }
    for name, table in exports.items():
        (OUT / (name + ".csv")).write_text(
            csv_text(table), encoding="utf8", newline="\n"
        )
    verify()
    print(csv_text(summary))


if __name__ == "__main__":
    rebuild()
