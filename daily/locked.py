"""Verify the published run plan. Only the explicit --run option opens the final dates."""

import argparse
import json
from datetime import datetime, timezone

from . import engine
from .ablation import DATES, OUT, visibility_key
from .grid import layouts, publish
from .news import ROOT, asdict, digest, extract, keys, save
from .player import replay
from .recent import CACHE, FINAL, SECTIONS, TRAIN, fetch_dates, read_day

PLAN = OUT / "holdout-plan.json"
MODULES = (
    "__init__",
    "engine",
    "grid",
    "news",
    "player",
    "recent",
    "ablation",
    "locked",
    "review",
)
LEARN = engine.RUN / "learn"


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def fingerprint():
    """Normalize checkout line endings, so a Windows clone and Unix clone agree."""
    return {
        name: digest((ROOT / "daily" / (name + ".py")).read_text(encoding="utf-8-sig"))
        for name in MODULES
    }


def plan_for(records):
    if (
        tuple(TRAIN) != DATES
        or [r["day"] for r in records] != TRAIN
        or len(set(FINAL)) != 3
        or set(FINAL) & set(TRAIN)
    ):
        raise ValueError("Unexpected training or evaluation split")
    state = engine.BASE
    for r in records:
        if r["before"] != state:
            raise ValueError("Broken policy history")
        state = r["after"]
    return dict(
        learning_dates=TRAIN,
        final_dates=FINAL,
        submission="2027-01-01",
        primary="adaptive",
        controls=["editorial", "visibility", "first_update"],
        metric="Number of dates with 5 or 6 solves for every persona on the same board",
        tie_policy="Report all results. Never select a replacement based on holdout scores.",
        limits=engine.LIMITS,
        policy=state,
        first_update=records[0]["after"],
        learning_digest=digest(records),
        code=fingerprint(),
    )


def validate_public():
    recorded = read(PLAN)
    if recorded != plan_for(read(OUT / "recent-learning.json")):
        raise ValueError(
            "Code, policy, split or learning history differs from the published plan"
        )
    return recorded


def check_dates(day):
    for topic in SECTIONS:
        articles = read(CACHE / day / (topic + ".json"))["articles"]
        if not articles:
            raise ValueError(f"No articles for {day} {topic}")
        for a in articles:
            stamp = datetime.fromisoformat(a["timestamp"].replace("Z", "+00:00"))
            if (
                not stamp.tzinfo
                or stamp.astimezone(timezone.utc).date().isoformat() != day
            ):
                raise ValueError(f"Publication timestamp mismatch on {day}")


def verify_local(plan):
    rows = read(LEARN / "summary.json")
    lines = [
        json.loads(s)
        for s in (LEARN / "improvement.jsonl").read_text(encoding="utf8").splitlines()
    ]
    if (
        digest(rows) != plan["learning_digest"]
        or rows != lines
        or read(LEARN / "policy.json") != plan["policy"]
    ):
        raise ValueError("Local learning artifacts differ from the plan")
    seen = set()
    for i, r in enumerate(rows, 1):
        day = r["day"]
        check_dates(day)
        stories = read_day(day, seen)
        if digest([asdict(s) for s in stories]) != r["snapshot"]:
            raise ValueError("Training snapshot changed")
        board = read(LEARN / "puzzles" / f"round-{i}.json")
        audit = read(LEARN / "audit" / f"round-{i}.json")
        engine.verify(board, stories)
        plays, trace = replay(board, stories)
        if (
            audit["traces"] != trace
            or engine.scores(plays) != r["scores"]
            or engine.update(r["before"], board, audit["evidence"], trace) != r["after"]
        ):
            raise ValueError("Learning update cannot be reproduced")
    return seen


def side_controls(day, stories, plan):
    """Select controls without receiving any outcome for the current day."""
    options = layouts(extract(stories), day)
    first = engine.select(options, plan["first_update"])
    # The visibility rule needs only the evidence mix and merit. Its mathematical
    # ranking is used here without giving the development-only loader a final date.
    best = max(options, key=visibility_key)
    return {"first_update": first, "visibility": best}


def evaluate(plan, train_keys, fetch=False):
    signature = digest(plan)
    folder = engine.RUN / "final"
    if (folder / "summary.json").exists():
        raise ValueError(
            "Existing final results found. Inspect the saved run to avoid overwriting it."
        )
    if fetch:
        fetch_dates(FINAL)
    seen = set()
    controls = []
    for day in FINAL:
        check_dates(day)
        stories = read_day(day, seen)
        if keys(stories) & train_keys:
            raise ValueError("An article overlaps the learning set")
        controls.append((stories, side_controls(day, stories, plan)))
    rows = engine.execute(FINAL, folder, plan["policy"], False)
    if digest(plan) != signature:
        raise ValueError("Run modified the frozen state")
    comparisons = []
    for r, (stories, arms) in zip(rows, controls, strict=True):
        if (
            r["before"] != plan["policy"]
            or r["after"] != plan["policy"]
            or r["snapshot"] != digest([asdict(s) for s in stories])
        ):
            raise ValueError("Policy or evaluation inputs changed")
        scores = dict(adaptive=r["scores"], editorial=r["baseline"])
        for arm, slots in arms.items():
            b, _ = publish(slots, r["day"], "reference")
            b["plays"], _ = replay(b, stories)
            engine.verify(b, stories)
            scores[arm] = engine.scores(b["plays"])
        comparisons.append(dict(day=r["day"], scores=scores))
    totals = {
        arm: sum(all(5 <= n <= 6 for n in row["scores"][arm]) for row in comparisons)
        for arm in ("adaptive", *plan["controls"])
    }
    save(
        folder / "comparison.json",
        dict(plan_digest=digest(plan), days=comparisons, days_in_band=totals),
    )
    from .review import build

    build(folder)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--local",
        action="store_true",
        help="Check the private learning snapshots and logs",
    )
    parser.add_argument(
        "--run", action="store_true", help="Open and score the three final dates"
    )
    parser.add_argument(
        "--fetch", action="store_true", help="Fetch final news before scoring"
    )
    args = parser.parse_args()
    if args.fetch and not args.run:
        parser.error("--fetch requires --run")
    plan = validate_public()
    print("Published plan matches the learning log and code.")
    if args.local or args.run:
        seen = verify_local(plan)
        print(
            "Learning dates, publication timestamps, plays and policy updates verified."
        )
    if args.run:
        evaluate(plan, seen, args.fetch)


if __name__ == "__main__":
    main()
