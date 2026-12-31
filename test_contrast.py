"""Reader and volunteer protocol tests. No downloads or human observations required."""

import csv
import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from daily.contrast import CLUES, RUN, TRAIN, compare, crossing_masks, panel, simulate
from daily.news import ROOT, Story
from daily.player import LIMITS, play
from daily.readers import Reader, build_reader, observe
from daily.study import Session, forecast, report

DOC = Story(
    "https://example.org/1",
    "2026-12-22",
    "sports",
    "Rivals celebrate",
    "Rome wins the cup",
)
ENTRY = dict(
    id="1A",
    answer="ROME",
    clue="___ wins the cup",
    rewrite="City that wins the cup",
    row=1,
    col=1,
    direction="across",
)
DAYS = [[(d, DOC, ENTRY, "....", "R...")] for d in TRAIN]


class ContrastTests(unittest.TestCase):
    def test_permission_before_index(self):
        for mode in ("original", "full", "lead", "skim", "headlines"):
            predict = build_reader([DOC], "current_affairs_fan", mode)
            self.assertEqual(predict(ENTRY["clue"], "R..."), "")
        self.assertEqual(
            build_reader([DOC], "sports_fan", "full")(ENTRY["clue"], "R..."), "ROME"
        )

    def test_equal_budget_and_different_order(self):
        sample = [("Title", "First sentence. plain words. London Paris.")]
        lead = observe(sample, "lead", 4)[0][1]
        skim = observe(sample, "skim", 4)[0][1]
        self.assertEqual(lead.split(), ["First", "sentence.", "plain", "words."])
        self.assertEqual(skim.split(), ["First", "sentence.", "London", "Paris."])
        self.assertEqual(observe(sample, "headlines"), (("Title", ""),))
        self.assertEqual(Reader(())("Rome wins", "...."), "")

    def test_crossing_position_fixed(self):
        other = dict(ENTRY, id="2D", answer="MAP", col=3, direction="down")
        self.assertEqual(
            [x[2] for x in crossing_masks([ENTRY, other])], ["..M.", "M.."]
        )
        board = {"words": [ENTRY, other]}

        def probe(clue, mask):
            if len(mask) == 4:
                return "ROME"
            return "MAP" if mask == "M.." else ""

        self.assertEqual(
            simulate(board, "sports_fan", probe, "clue", True)["solved"], 2
        )
        self.assertEqual(
            simulate(board, "sports_fan", probe, "clue", False)["solved"], 1
        )

    def test_unpaired_rejected(self):
        rows = [
            dict(day="x", id=i, persona="a", style="rewrite", reader=r, correct=True)
            for i, r in enumerate(("original", "full"))
        ]
        with self.assertRaises(ValueError):
            list(compare(rows))

    def test_public_totals(self):
        self.assertEqual(list(json.loads(CLUES.read_text(encoding="utf-8-sig"))), TRAIN)
        with (ROOT / "results/clue-minilm.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for r in rows:
            self.assertEqual(int(r["probes"]), 120)
            self.assertEqual(
                int(r["unassisted"]) + int(r["helped"]) - int(r["harmed"]),
                int(r["one_letter"]),
            )
        with (ROOT / "results/clue-pairs.csv").open() as f:
            for p in csv.DictReader(f):
                counts = {
                    r["reader"]: int(r["unassisted"])
                    for r in rows
                    if r["style"] == "rewrite"
                }
                self.assertEqual(
                    counts[p["base"]], int(p["both_correct"]) + int(p["lost"])
                )
                self.assertEqual(
                    counts[p["other"]], int(p["both_correct"]) + int(p["gained"])
                )
                self.assertEqual(
                    120, counts[p["base"]] + int(p["gained"]) + int(p["both_wrong"])
                )

    @unittest.skipUnless(
        (RUN / "learn/summary.json").exists(), "Private learning snapshots absent"
    )
    def test_original_reproduces_all_sessions(self):
        for _, stories, board in panel():
            for who in LIMITS:
                for letters in (False, True):
                    reader = build_reader(stories, who, "original")
                    trial = simulate(board, who, reader, "clue", letters)
                    log, trace = play(board, stories, who, letters=letters)
                    self.assertEqual(log["words_solved"], trial["solved"])
                    self.assertEqual(log["gave_up"], trial["gave_up"])
                    self.assertEqual(
                        [r["guess"] for r in trace],
                        [r["guess"] for r in trial["trace"]],
                    )


class StudyTests(unittest.TestCase):
    def test_exposure_is_separate(self):
        def view(ms):
            return forecast(DOC, ENTRY["clue"], "....", "solve", [ms])

        self.assertEqual(view(499)["visible"], "")
        self.assertEqual(view(500)["visible"], "ROME")
        self.assertEqual(view(0)["full"], "ROME")

    def test_bad_dwell_stale_and_partial(self):
        with tempfile.TemporaryDirectory() as t:
            s = Session(DAYS, random.Random(1), Path(t), "solve")
            req = s.public()
            self.assertNotIn("clue", req)
            with self.assertRaises(ValueError):
                s.advance(dict(req, dwell=[-1]))
            task = s.advance(dict(req, dwell=[500]))
            for key in ("answer", "title", "paragraphs", "readers"):
                self.assertNotIn(key, task)
            with self.assertRaises(ValueError):
                s.advance(dict(req, dwell=[500]))
            with self.assertRaises(ValueError):
                s.advance(dict(task, response="BAD"))
            s.advance(dict(task, response="ROME"))
            self.assertFalse(list(Path(t).iterdir()))

    def test_complete_without_retaining_raw_responses(self):
        for role, value in (
            ("choose", "Rome unicorn"),
            ("recall", "unicorn in rome"),
            ("solve", "ROME"),
        ):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as t:
                folder = Path(t)
                s = Session(DAYS, random.Random(2), folder, role)
                self.assertEqual(len(set(c for _, c in s.trials)), 4)
                for _ in range(5):
                    task = s.advance(dict(s.public(), dwell=[550]))
                    s.advance(dict(task, response=value))
                self.assertEqual(s.public(), {"phase": "done"})
                (file,) = folder.glob("*.json")
                text = file.read_text()
                for token in ("rome", "unicorn", "response", "token"):
                    self.assertNotIn(token, text.lower())
                rows = json.loads(text)["rows"]
                self.assertEqual(len(rows), 5)
                self.assertTrue(
                    all(r["correct" if role == "solve" else "mentioned"] for r in rows)
                )
                with redirect_stdout(io.StringIO()) as out:
                    report(folder)
                self.assertIn("5 trials", out.getvalue())
