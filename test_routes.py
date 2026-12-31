"""Replay checks run from the public artifacts, without a model or article cache."""

import csv
import json
import unittest

from daily.news import ROOT, Story
from daily.opening import RULES, Feature, Search, choose
from daily.player import LIMITS, coords
from daily.recent import TRAIN
from daily.routes import attribution, run_path, vocabulary

OUT = ROOT / "results"


def read_csv(file):
    with (OUT / file).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


class OpeningTests(unittest.TestCase):
    def test_joint_credit_and_irrelevant_letter(self):
        def mock(clue, mask):
            return "ROME" if mask[0] == "R" and mask[2] == "M" else "HOME"

        event = attribution("city", "ROME", "R.ME", {0: "1A", 2: "2A", 3: "3A"}, mock)
        self.assertEqual(
            event, dict(blank="HOME", delta=1, credit={"1A": 0.5, "2A": 0.5, "3A": 0})
        )

    def test_no_extra_information(self):
        calls = []

        def mock(clue, mask):
            calls.append((clue, mask))
            return ""

        # A pass must count. Unreached entries must not be counted as misses.
        board = dict(
            words=[
                dict(
                    id=str(i),
                    row=i,
                    col=1,
                    direction="across",
                    answer="ROME",
                    clue=str(i),
                )
                for i in range(1, 9)
            ]
        )
        run = run_path(board, "sports_fan", mock, "clue", "5", set())
        self.assertEqual([e["id"] for e in run["trace"]], ["5", "1", "2"])
        self.assertEqual(run["unseen"], 5)
        self.assertTrue(all(m == "...." for _, m in calls))

    def test_reader_visibility(self):
        doc = Story(
            "test", TRAIN[0], "sports", "Weather", " ".join(["sun"] * 100 + ["Rome"])
        )
        self.assertNotIn("ROME", vocabulary([doc], "sports_fan", "lead"))
        self.assertNotIn("ROME", vocabulary([doc], "entertainment_fan", "full"))
        self.assertIn("ROME", vocabulary([doc], "sports_fan", "full"))

    def test_personal_and_shared_choices(self):
        features = [
            Feature("1A", "sports", False, 3, 2),
            Feature("2D", "entertainment", True, 1, 1),
        ]
        self.assertEqual(choose(features, "sports_fan", "interest"), "1A")
        self.assertEqual(choose(features, "entertainment_fan", "interest"), "2D")
        for p in LIMITS:
            self.assertEqual(choose(features, p, "headline"), "2D")
        with self.assertRaises(ValueError):
            choose(features, "sports_fan", "lookahead")

    def test_past_only(self):
        search = Search()
        f = [Feature("1A", "sports", False, 1, 0), Feature("2D", "sports", True, 2, 1)]
        d = search.decide(TRAIN[0], f)
        self.assertEqual(d["rule"], "printed")
        observations = {
            p: {
                x.id: dict(
                    first=x.headline, through_three=2, in_band=False, finished=True
                )
                for x in f
            }
            for p in LIMITS
        }
        search.update(d, observations)
        self.assertEqual(search.decide(TRAIN[1], f)["rule"], "central")
        self.assertEqual(d["trained_on"], [])
        with self.assertRaises(ValueError):
            search.update(d, observations)
        with self.assertRaises(ValueError):
            search.decide(TRAIN[0], f)


class PublicArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (OUT / "opening-replay.html").read_text(encoding="utf8")
        cls.days = json.loads(
            text.split("const days=", 1)[1].split(";\nconst $=", 1)[0]
        )
        cls.log = json.loads(
            (OUT / "opening-decisions.json").read_text(encoding="utf8")
        )

    def test_rebuild_learning_from_published_paths(self):
        search = Search()
        self.assertEqual(len(self.days), 5)
        self.assertEqual([d["action"] for d in self.days], self.log["rounds"])
        for day, d in zip(TRAIN, self.days, strict=True):
            a = d["action"]
            pick = search.decide(day, [Feature(**r) for r in a["features"]])
            self.assertEqual(pick, {k: v for k, v in a.items() if k != "feedback"})
            observations = {}
            for who, routes in d["routes"]["full"].items():
                observations[who] = {}
                for start, (_, _, keys) in routes.items():
                    checks = [d["events"][i]["correct"] for i in keys]
                    observations[who][start] = dict(
                        first=checks[0],
                        through_three=sum(checks[:3]),
                        in_band=5 <= sum(checks) <= 6,
                        finished=len(checks) == 8,
                    )
            self.assertEqual(search.update(pick, observations), a["feedback"])

    def test_earned_letters_and_termination_all_720_routes(self):
        count = 0
        for d in self.days:
            entries = {w["id"]: w for w in d["entries"]}
            for w in entries.values():
                self.assertTrue({"source", "clue"}.isdisjoint(w))
            for fans in d["routes"].values():
                for who, starts in fans.items():
                    for start, (_, gave_up, keys) in starts.items():
                        count += 1
                        prior = {}
                        owners = {}
                        pending = list(entries)
                        streak = 0
                        for step, k in enumerate(keys):
                            self.assertLess(streak, LIMITS[who])
                            e = d["events"][k]
                            next_id = (
                                start
                                if not step
                                else max(
                                    pending,
                                    key=lambda i: sum(
                                        c in prior for c in coords(entries[i])
                                    ),
                                )
                            )
                            self.assertEqual(e["id"], next_id)
                            pending.remove(next_id)
                            w = entries[next_id]
                            cells = coords(w)
                            self.assertEqual(
                                e["mask"], "".join(prior.get(c, ".") for c in cells)
                            )
                            self.assertEqual(
                                set(e["credit"]),
                                {owners[c] for c in cells if c in owners},
                            )
                            self.assertEqual(e["correct"], e["guess"] == w["answer"])
                            self.assertAlmostEqual(
                                sum(e["credit"].values()), e["delta"], places=5
                            )
                            self.assertEqual(
                                e["delta"],
                                int(e["correct"]) - int(e["blank"] == w["answer"]),
                            )
                            if e["correct"]:
                                prior.update(zip(cells, e["guess"]))
                                owners.update({c: next_id for c in cells})
                                streak = 0
                            else:
                                streak += 1
                        self.assertEqual(gave_up, streak == LIMITS[who])
                        self.assertTrue(gave_up or not pending)
        self.assertEqual(count, 720)

    def test_counts_and_original_replay(self):
        data = read_csv("routes-minilm.csv")
        self.assertEqual(len(data), 6 * 2 * (len(RULES) + 1))
        self.assertEqual(
            [r for r in data if r["reader"] != "semantic"], read_csv("routes.csv")
        )
        ref = {(r["reader"], r["style"]): r for r in read_csv("clue-minilm.csv")}
        for row in data:
            self.assertEqual(
                120,
                sum(
                    int(row[k])
                    for k in (
                        "independent",
                        "rescues",
                        "absent",
                        "competing",
                        "pass",
                        "unseen",
                    )
                ),
            )
            if row["rule"] == "printed":
                source = ref[row["reader"], row["style"]]
                for k in ("solved", "in_band", "days_in_band", "unseen"):
                    self.assertEqual(row[k], source[k])
                self.assertEqual(row["no_letters"], source["without_letters"])
                self.assertEqual(row["gave_up"], source["stopped"])
