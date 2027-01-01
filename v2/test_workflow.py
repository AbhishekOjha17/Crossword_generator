import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from .creator import START, check_clues, grounding, predict, review_rows
from .experiment import read, run, summary, validate_split
from .policy import review
from .provider import MODEL, Groq, Paused, save
from .simulator import Simulator


class ControlTests(unittest.TestCase):
    def test_review_pairing_requires_a_whole_source_word(self):
        data = [
            dict(id="2A", answer="LAW", span="KP Law represented the players."),
            dict(id="3D", answer="WALL", span="Debut on Wall Street."),
        ]
        clues = {"3D": "Street in the market", "2A": "KP’s second half"}
        rows = review_rows(data, clues, {"2A": "", "3D": "MAIN"})
        self.assertEqual(rows["2A"]["answer_in_source"], "Law")
        self.assertEqual(rows["3D"]["reference"], data[1]["span"])
        self.assertEqual(rows["3D"]["clue"], clues["3D"])
        self.assertIsNone(rows["2A"]["other_guess"])
        data[0]["span"] = "The lawyers represented the players."
        with self.assertRaises(ValueError):
            review_rows(data, clues, {"2A": "", "3D": "MAIN"})

    def row(self):
        return dict(
            before=START,
            scores=[3, 5, 5],
            plans={},
            entries=[],
            traces={
                "sports_fan": [
                    dict(
                        word="1A",
                        guess="RIVER",
                        correct=False,
                        support="unknown",
                        donors=[],
                        rival="",
                        turn=1,
                    )
                ]
            },
        )

    def test_change_is_bounded_and_no_other_state_is_carried(self):
        state, decision = review(self.row(), Simulator())
        self.assertEqual(state, dict(START, headlines=5))
        self.assertEqual(START["headlines"], 4)
        for mutation in [
            dict(control="model"),
            dict(value=6),
            dict(value=True),
            dict(evidence="sports_fan:3"),
            dict(value=5.0),
        ]:
            with self.assertRaises(ValueError):
                review(self.row(), lambda *args: dict(decision, **mutation))

    def test_hold_cannot_forecast_hypothetical_switch(self):
        row = self.row()
        row["scores"] = [5, 6, 5]
        state, held = review(row, Simulator())
        self.assertEqual(state, START)
        held["prediction"] = "If focus is changed to sports, solves may increase"
        with self.assertRaises(ValueError):
            review(row, lambda *args: held)

    def test_grounding_and_clue_leaks(self):
        data = [
            dict(
                id="1A",
                answer="BUD",
                span="Bud Selig discussed the baseball strike in 1994.",
            )
        ]
        self.assertEqual({}, grounding({"1A": "Selig of baseball"}, data))
        self.assertIn(
            "1A", grounding({"1A": "Baseball commissioner before 1998"}, data)
        )
        self.assertIn("1A", grounding({"1A": "Secret hockey player"}, data))
        self.assertIn("1A", grounding({"1A": "Baseball launch site"}, data))
        for clue in (
            "This answer is B-U-D",
            "Mail ___ clue",
            "[TARGET] is here",
            "Two words",
        ):
            with self.assertRaises(ValueError):
                check_clues({"1A": clue}, data)

    def test_reject_impossible_dependency(self):
        entries = [dict(id=str(i), topic="sports", depth="headline") for i in range(8)]

        def scripted(*_):
            return dict(
                plans={
                    fan: dict(order=list("01234567"), solves=["1"], edges=[["1", "0"]])
                    for fan in (
                        "sports_fan",
                        "entertainment_fan",
                        "current_affairs_fan",
                    )
                }
            )

        with self.assertRaises(ValueError):
            predict(entries, START, [["0", "1"]], scripted)

    def test_keep_forecast_and_separate_unearnable_letters(self):
        entries = [dict(id=str(i)) for i in range(8)]
        edges = [["0", "1"], ["1", "2"]]
        plan = dict(order=list("01234567"), solves=["1"], edges=edges)
        fans = ["sports_fan", "entertainment_fan", "current_affairs_fan"]
        result = predict(
            entries, START, edges, lambda *_: dict(plans=dict.fromkeys(fans, plan))
        )
        for fan in fans:
            self.assertEqual(result[fan]["edges"], [["1", "2"]])
            self.assertEqual(result[fan]["unsolved_donor_edges"], [["0", "1"]])
            self.assertEqual(result[fan]["order"], plan["order"])
            self.assertEqual(result[fan]["solves"], plan["solves"])

    def test_goal_is_person_level(self):
        self.assertEqual(
            summary([{"scores": s} for s in [[4, 6, 8], [5, 5, 6], [6, 6, 6]]]),
            dict(
                days=3, wins=2, first_hit=2, first_consecutive_pair=3, gap=3, mean_gap=1
            ),
        )


class ProviderTests(unittest.TestCase):
    def test_no_fallback_no_secret_storage_and_resumable(self):
        with (
            TemporaryDirectory() as tmp,
            patch("v2.provider.key", return_value="fake-secret"),
            patch("v2.provider.requests.post") as post,
        ):
            folder = Path(tmp)
            ok = Mock(status_code=200)
            ok.json.return_value = dict(
                model=MODEL,
                choices=[dict(message=dict(content='{"move":1}'))],
                usage=dict(total_tokens=300),
            )
            post.return_value = ok
            for _ in range(2):
                client = Groq(folder, folder / "responses", len)
                self.assertEqual(client("player", "request", {}), {"move": 1})
            self.assertEqual(post.call_count, 1)
            self.assertFalse(
                any("fake-secret" in f.read_text() for f in folder.rglob("*.json"))
            )
            post.return_value = Mock(status_code=429, headers={})
            with self.assertRaises(Paused):
                client("player", "request", {"new": 1})
            self.assertEqual(post.call_count, 2)
            with self.assertRaises(Paused):
                client("player", "request", {"new": "x" * 8500})
            self.assertEqual(post.call_count, 2)


class ExperimentTests(unittest.TestCase):
    def test_freeze_resume_and_matched_arms(self):
        days = [
            ((date(2026, 10, 1) + timedelta(days=i)).isoformat(), [], {})
            for i in range(33)
        ]
        with self.assertRaises(ValueError):
            validate_split(days[:-1] + days[:1])
        with self.assertRaises(ValueError):
            validate_split(days[:-1])

        def fake_game(snap, before, ask, folder, c, learn, **kw):
            day = snap[0]
            after = (
                dict(before, headlines=5 if before["headlines"] == 4 else 4)
                if learn
                else before
            )
            from daily.news import digest

            record = dict(
                day=day,
                scores=[5, 6, 5],
                snapshot=digest([]),
                plans={},
                memory={},
                before=before,
                after=after,
                review={"control": "hold"},
                routes={},
                entries=[],
                traces={},
            )
            save(folder / "round.json", record)
            save(folder / "puzzle.json", {})
            return record

        def fake_v1(snap, policy, learn):
            return dict(after=policy, scores=[6, 6, 6])

        with (
            TemporaryDirectory() as tmp,
            patch("builtins.print"),
            patch("v2.experiment.game", side_effect=fake_game) as work,
            patch("v2.experiment.v1", side_effect=fake_v1),
        ):
            root = Path(tmp)
            args = days, Simulator(), root, None
            run(*args, stage="five")
            self.assertEqual(work.call_count, 5)
            saved = (root / "frozen/day-5.json").read_bytes()
            run(*args, stage="thirty")
            self.assertEqual(work.call_count, 35)
            self.assertFalse((root / "metrics.json").exists())
            rows, tests = run(*args)
            self.assertEqual((len(rows), len(tests)), (30, 18))
            self.assertEqual(work.call_count, 50)
            self.assertEqual(saved, (root / "frozen/day-5.json").read_bytes())
            self.assertEqual(
                read(root / "frozen/recent-five.json")["dates"],
                [d[0] for d in days[25:30]],
            )
            self.assertEqual({t["day"] for t in tests}, {d[0] for d in days[30:]})
            run(*args)
            self.assertEqual(work.call_count, 50)
            with self.assertRaises(ValueError):
                run(*args, mode="uniform")
            target = root / "learn" / days[0][0] / "round.json"
            save(target, dict(read(target), scores=[8, 8, 8]))
            with self.assertRaises(ValueError):
                run(*args)
