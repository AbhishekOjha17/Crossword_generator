"""Select the first highlighted entry. No access to player outcomes on the current date."""

from collections import Counter
from dataclasses import asdict, dataclass

from .news import words
from .player import LIMITS, coords

RULES = ("printed", "central", "headline", "interest", "bridge", "specialist")
METRICS = ("first", "through_three", "in_band", "finished")


@dataclass(frozen=True)
class Feature:
    id: str
    topic: str
    headline: bool
    degree: int
    cross_topic: int


def graph(board):
    """Strip each entry to creator-side structural features before making a choice."""
    items = board["words"]
    cells = {w["id"]: set(coords(w)) for w in items}
    result = []
    for w in items:
        peers = [p for p in items if p is not w and cells[w["id"]] & cells[p["id"]]]
        result.append(
            Feature(
                w["id"],
                w["topic"],
                w["answer"] in words(w["source"]["title"]),
                len(peers),
                sum(p["topic"] != w["topic"] for p in peers),
            )
        )
    return result


def choose(features, persona, rule):
    if persona not in LIMITS or rule not in RULES:
        raise ValueError("Unknown persona or rule")

    def score(f):
        mine = f.topic + "_fan" == persona
        return {
            "printed": (),
            "central": (f.degree,),
            "headline": (f.headline, f.degree),
            "interest": (mine, f.headline, f.degree),
            "bridge": (mine, f.headline, f.cross_topic, f.degree),
            "specialist": (mine, not f.headline, f.degree),
        }[rule]

    return max(features, key=score).id


class Search:
    """Direct search over six fixed policies. All ties resolve in declaration order."""

    def __init__(self):
        self.totals = {r: Counter() for r in RULES}
        self.history = []

    def decide(self, day, features):
        if self.history and day <= self.history[-1]:
            raise ValueError("A decision must follow training dates")
        scores = {r: [values[m] for m in METRICS] for r, values in self.totals.items()}
        rule = max(RULES, key=scores.get)
        picks = {p: {r: choose(features, p, r) for r in RULES} for p in LIMITS}
        for p in picks:
            picks[p]["adaptive"] = picks[p][rule]
        return dict(
            day=day,
            trained_on=self.history.copy(),
            scores=scores,
            rule=rule,
            picks=picks,
            features=list(map(asdict, features)),
        )

    def update(self, decision, observations):
        """Observe only full-context rewrite rollouts from this development day."""
        if decision["trained_on"] != self.history:
            raise ValueError("Stale decision")
        changes = {r: Counter() for r in RULES}
        for who in LIMITS:
            for r in RULES:
                row = observations[who][decision["picks"][who][r]]
                changes[r].update({m: int(row[m]) for m in METRICS})
        for r in RULES:
            self.totals[r].update(changes[r])
        self.history.append(decision["day"])
        return {r: [changes[r][m] for m in METRICS] for r in RULES}
