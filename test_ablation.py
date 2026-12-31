"""Tests for the published comparisons and frozen evaluation, using development data only."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from daily import ablation as a
from daily import engine, locked
from daily.news import digest, keys, save


class SelectionAudit(unittest.TestCase):
    def test_visibility(self):
        self.assertEqual(a.visibility("HHHHSSCE"), (6, 5, 5))
        self.assertEqual(a.distance((4, 6, 8)), 3)
        self.assertGreater(a.rank_key((6, 5, 5), 1), a.rank_key((4, 6, 8), 100))
        self.assertGreater(a.rank_key((6, 5, 5), 2), a.rank_key((6, 5, 5), 1))

    def test_forbid_future_or_incomplete_histories(self):
        first = a.Design(a.DATES[0], 0, "a", "HHHHESCS", 1)
        later = a.Design(a.DATES[2], 0, "b", "HHHHHSCE", 2)
        with self.assertRaises(ValueError):
            a.plan([first], [{"day": first.day}])
        with self.assertRaises(ValueError):
            a.plan([later], [])
        with self.assertRaises(ValueError):
            a.plan([first, later], [])
        with self.assertRaises(ValueError):
            a.Design("2026-12-31", 0, "future", "HHHHHSCE", 2)

    def test_first_update_is_static(self):
        pool = [
            a.Design(a.DATES[2], 0, "easy", "HHHHHHHH", 9),
            a.Design(a.DATES[2], 1, "mixed", "HHHHHSCE", 5),
        ]
        initial = {"rule": "editorial"}
        later = {
            "rule": "minimax",
            "observed": {
                "headline": [20, 20],
                "specialist": [8, 8],
                "outside": [0, 12],
            },
        }
        history = [
            {"day": a.DATES[0], "after": initial},
            {"day": a.DATES[1], "after": later},
        ]
        picks = a.plan(pool, history)
        self.assertEqual(picks["first_update"], pool[0])
        self.assertEqual(picks["adaptive"], pool[1])
        self.assertEqual(picks["visibility"], pool[1])

    def test_public_reconstruction(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rows, summary = a.verify()
        self.assertEqual((len(rows), len(summary)), (80, 16))
        original = [r for r in summary if r["view"] == "original"]
        self.assertEqual([r["days"] for r in original], [1, 5, 4, 4])
        matrix = a.read_csv(a.OUT / "visibility-check.csv")
        for r in matrix:
            self.assertEqual(
                int(r["boards"]),
                sum(
                    int(r[k])
                    for k in ("true_pass", "false_pass", "true_fail", "false_fail")
                ),
            )
        forecasts = a.read_csv(a.OUT / "creator-forecasts.csv")
        self.assertTrue(all(int(r["persona_scores"]) == 816 for r in forecasts))

    def test_public_plan_and_changed_code(self):
        plan = locked.validate_public()
        self.assertEqual(plan["primary"], "adaptive")
        self.assertEqual(plan["final_dates"][-1], "2026-12-31")
        with patch.object(locked, "fingerprint", return_value={}):
            with self.assertRaises(ValueError):
                locked.validate_public()

    def test_bad_timestamp(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(locked, "CACHE", Path(tmp)),
        ):
            date = a.DATES[0]
            save(
                Path(tmp) / date / "sports.json",
                dict(articles=[dict(timestamp=date + "T01:30:00+05:30")]),
            )
            with self.assertRaisesRegex(ValueError, "timestamp"):
                locked.check_dates(date)

    def test_no_fetch_on_check(self):
        with (
            patch("sys.argv", ["daily.locked"]),
            patch.object(locked, "fetch_dates") as fetch,
            patch.object(locked, "read_day") as read,
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                locked.main()
            read.assert_not_called()
            fetch.assert_not_called()

    @unittest.skipUnless(
        (locked.LEARN / "summary.json").exists(), "Private development snapshot absent"
    )
    def test_private_inputs_reproduce_learning(self):
        self.assertTrue(locked.verify_local(locked.validate_public()))

    @unittest.skipUnless(
        (locked.LEARN / "summary.json").exists(), "Private development snapshot absent"
    )
    def test_rehearse_three_exports_on_practice_data(self):
        plan = locked.validate_public()
        signature = digest(plan)
        days = list(a.DATES[:3])
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(engine, "RUN", Path(temp)),
            patch.object(locked, "FINAL", days),
            patch.object(
                locked, "fetch_dates", side_effect=AssertionError("Network disabled")
            ),
            patch.object(
                engine, "update", side_effect=AssertionError("Unexpected learning")
            ),
        ):
            overlap = keys(locked.read_day(days[0], set()))
            with self.assertRaisesRegex(ValueError, "overlaps"):
                locked.evaluate(plan, overlap)
            with contextlib.redirect_stdout(io.StringIO()):
                locked.evaluate(plan, set())
            dest = Path(temp) / "final"
            comparison = locked.read(dest / "comparison.json")
            self.assertEqual(signature, digest(plan))
            self.assertEqual(comparison["plan_digest"], signature)
            self.assertEqual(set(comparison["days_in_band"]), set(a.ARMS))
            self.assertTrue((dest / "review.html").is_file())
            refs = a.read_csv(a.OUT / "creator-choices.csv")
            for index, day in enumerate(days, 1):
                payload = locked.read(dest / "puzzles" / f"final-{index}.json")
                self.assertEqual(
                    (payload["puzzle_id"], payload["news_date"]),
                    (f"final-{index}", day),
                )
                scores = comparison["days"][index - 1]["scores"]
                for arm in ("editorial", "visibility"):
                    row = next(
                        r
                        for r in refs
                        if r["arm"] == arm
                        and r["day"] == day
                        and r["view"] == "original"
                    )
                    self.assertEqual(tuple(scores[arm]), a.unpack(row["scores"]))
            with self.assertRaisesRegex(ValueError, "Existing"):
                locked.evaluate(plan, set(), fetch=True)
