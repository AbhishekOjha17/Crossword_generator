"""Replay board choices from prior observations. No article or model access needed."""

import csv
import io
import json
from collections import Counter
from dataclasses import dataclass
from statistics import mean

from .news import ROOT

OUT = ROOT / "results"
ARMS = ("editorial", "visibility", "first_update", "adaptive")
VIEWS = ("original", "lead", "skim", "context")
CATEGORIES = "SEC"
DATES = ("2026-12-22", "2026-12-23", "2026-12-24", "2026-12-27", "2026-12-28")


@dataclass(frozen=True)
class Design:
    day: str
    index: int
    board: str
    mix: str
    merit: float

    def __post_init__(self):
        if len(self.mix) != 8 or set(self.mix) - set("HSEC") or self.day not in DATES:
            raise ValueError("Invalid development design")


def distance(scores):
    return sum(max(0, 5 - x, x - 6) for x in scores)


def csv_text(rows):
    text = io.StringIO()
    w = csv.DictWriter(text, fieldnames=rows[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return text.getvalue()


def features(slots):
    cells = Counter(c for s in slots for c in s.points())
    merit = sum(s.e.prominence for s in slots) + 0.25 * sum(
        n > 1 for n in cells.values()
    )
    # Preserve insertion order, including floating-point tie breaks from the live engine.
    mix = "".join(
        "H" if s.e.depth == "headline" else s.e.story.topic[0].upper() for s in slots
    )
    return mix, merit


def visibility(mix):
    return tuple(mix.count("H") + mix.count(topic) for topic in CATEGORIES)


def rank_key(expected, merit):
    errors = [max(0, 5 - x, x - 6) for x in expected]
    return -max(errors), -sum(errors), -sum(abs(x - 5.5) for x in expected), merit


def visibility_key(slots):
    mix, merit = features(slots)
    return rank_key(visibility(mix), merit)


def forecast(d, state):
    # The fixed rule has no fitted probabilities. A permitted span counts as one.
    if state is None:
        return visibility(d.mix)
    odds = {k: (hits + 1) / (n + 2) for k, (hits, n) in state["observed"].items()}
    return tuple(
        sum(
            odds["headline" if c == "H" else "specialist" if c == topic else "outside"]
            for c in d.mix
        )
        for topic in CATEGORIES
    )


def select(pool, state):
    def key(d):
        if state is not None and state["rule"] == "editorial":
            return (d.merit,)
        return rank_key(forecast(d, state), d.merit)

    return max(pool, key=key)


def plan(pool, history):
    """Only the completed prefix of the learning log may be passed here."""
    day = pool[0].day
    if (
        any(d.day != day for d in pool)
        or tuple(r["day"] for r in history) != DATES[: DATES.index(day)]
    ):
        raise ValueError("Only earlier development rounds may inform today's ranking")
    initial = {"rule": "editorial"}
    policies = {
        "editorial": initial,
        "visibility": None,
        "first_update": history[0]["after"] if history else initial,
        "adaptive": history[-1]["after"] if history else initial,
    }
    return {rule: select(pool, state) for rule, state in policies.items()}


def unpack(text):
    values = tuple(map(int, text.split("/")))
    if len(values) != 3 or any(v < 0 or v > 8 for v in values):
        raise ValueError("Invalid persona result")
    return values


def summarize(rows):
    summary = []
    for view in VIEWS:
        for arm in ARMS:
            sub = [r for r in rows if r["view"] == view and r["arm"] == arm]

            def stats(part):
                scores = [unpack(r["scores"]) for r in part]
                return (
                    sum(distance(s) == 0 for s in scores),
                    sum(5 <= x <= 6 for s in scores for x in s),
                    sum(map(distance, scores)),
                )

            days, people, loss = stats(sub)
            later, _, later_loss = stats(sub[1:])
            summary.append(
                dict(
                    view=view,
                    arm=arm,
                    days=days,
                    persona_sessions=people,
                    distance=loss,
                    days_after_first=later,
                    distance_after_first=later_loss,
                )
            )
    return summary


def analyze(records, pools, outcomes):
    if tuple(r["day"] for r in records) != DATES:
        raise ValueError("Expected exactly the learning dates")
    if set(pools) != set(DATES):
        raise ValueError("Missing or extra pool")
    history = []
    rows = []
    for r in records:
        day = r["day"]
        pool = pools[day]
        if [d.index for d in pool] != list(range(r["legal"])) or len(
            {d.board for d in pool}
        ) != len(pool):
            raise ValueError("Candidate pool is incomplete, duplicated or reordered")
        # Selection receives neither the reader scores nor the current day's update.
        picks = plan(pool, history)
        if picks["adaptive"].board != r["board"]:
            raise ValueError("Cannot reconstruct actual policy")
        if history and history[-1]["after"] != r["before"]:
            raise ValueError("Broken policy chain")
        for view in VIEWS:
            scores = {d.board: unpack(outcomes[day, d.board][view]) for d in pool}
            hits = sum(distance(s) == 0 for s in scores.values())
            for arm, d in picks.items():
                values = scores[d.board]
                if view == "original" and arm in ("editorial", "adaptive"):
                    field = "scores" if arm == "adaptive" else "baseline"
                    if list(values) != r[field]:
                        raise ValueError("Replay differs from learning log")
                rows.append(
                    dict(
                        day=day,
                        view=view,
                        arm=arm,
                        index=d.index,
                        board=d.board,
                        mix=d.mix,
                        scores="/".join(map(str, values)),
                        distance=distance(values),
                        eligible=len(pool),
                        target_boards=hits,
                    )
                )
        history.append(r)
    return rows, summarize(rows)


def prediction_errors(records, pools, outcomes):
    """Predict every candidate with prior data, not only those the creator preferred."""
    forecasts = []
    for view in VIEWS:
        for arm in ("visibility", "first_update", "adaptive"):
            all_errors = []
            daily = []
            for i, day in enumerate(DATES[1:], start=1):
                state = {
                    "visibility": None,
                    "first_update": records[0]["after"],
                    "adaptive": records[i - 1]["after"],
                }[arm]
                errors = []
                for d in pools[day]:
                    expected = forecast(d, state)
                    actual = unpack(outcomes[day, d.board][view])
                    errors.extend(
                        abs(a - b) for a, b in zip(expected, actual, strict=True)
                    )
                daily.append(mean(errors))
                all_errors.extend(errors)
            forecasts.append(
                dict(
                    view=view,
                    arm=arm,
                    persona_scores=len(all_errors),
                    pooled_mae=round(mean(all_errors), 5),
                    equal_day_mae=round(mean(daily), 5),
                    **{
                        day: round(error, 5)
                        for day, error in zip(DATES[1:], daily, strict=True)
                    },
                )
            )
    return forecasts


def visibility_diagnostic(pools, outcomes):
    result = []
    for day, items in pools.items():
        for view in VIEWS:
            pairs = [
                (forecast(d, None), unpack(outcomes[day, d.board][view])) for d in items
            ]
            result.append(
                dict(
                    day=day,
                    view=view,
                    boards=len(pairs),
                    exact_triples=sum(a == b for a, b in pairs),
                    exact_personas=sum(
                        x == y for a, b in pairs for x, y in zip(a, b, strict=True)
                    ),
                    true_pass=sum(
                        not distance(a) and not distance(b) for a, b in pairs
                    ),
                    false_pass=sum(
                        not distance(a) and bool(distance(b)) for a, b in pairs
                    ),
                    false_fail=sum(
                        bool(distance(a)) and not distance(b) for a, b in pairs
                    ),
                    true_fail=sum(
                        bool(distance(a)) and bool(distance(b)) for a, b in pairs
                    ),
                )
            )
    return result


def read_csv(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def verify(folder=OUT):
    records = json.loads((folder / "recent-learning.json").read_text(encoding="utf8"))
    pools = {day: [] for day in DATES}
    for x in read_csv(folder / "board-designs.csv"):
        d = Design(**(x | dict(index=int(x["index"]), merit=float(x["merit"]))))
        pools[d.day].append(d)
    scores = read_csv(folder / "board-scores.csv")
    lookup = {(r["day"], r["board"]): r for r in scores}
    if len(scores) != len(lookup) or set(lookup) != {
        (day, d.board) for day, ds in pools.items() for d in ds
    }:
        raise ValueError("Missing, duplicate or extra outcome")
    rows, summary = analyze(records, pools, lookup)
    for name, data in (
        ("creator-choices", rows),
        ("creator-controls", summary),
        ("creator-forecasts", prediction_errors(records, pools, lookup)),
        ("visibility-check", visibility_diagnostic(pools, lookup)),
    ):
        if csv_text(data) != (folder / (name + ".csv")).read_text(encoding="utf8"):
            raise ValueError("Published results differ from reconstruction")
    print(
        f"Verified {len(lookup)} candidate records, {len(rows)} comparisons and {len(summary)} summaries"
    )
    return rows, summary


if __name__ == "__main__":
    verify()
