import json
import unittest
from copy import deepcopy

from v2.play import compare_route, play


def board():
    return {
        "grid": [
            "##CAT####",
            "###R#####",
            "###K#####",
            "#########",
            "DOG######",
            "#########",
            "PIG######",
            "#########",
            "MOP######",
        ],
        "words": [
            dict(
                id="1A",
                row=1,
                col=3,
                direction="across",
                answer="CAT",
                clue="House pet",
            ),
            dict(
                id="2D",
                row=1,
                col=4,
                direction="down",
                answer="ARK",
                clue="An old boat",
            ),
            dict(
                id="3A",
                row=5,
                col=1,
                direction="across",
                answer="DOG",
                clue="Barking pet",
            ),
            dict(
                id="4A",
                row=7,
                col=1,
                direction="across",
                answer="PIG",
                clue="Farm animal",
            ),
            dict(
                id="5A",
                row=9,
                col=1,
                direction="across",
                answer="MOP",
                clue="Floor cleaner",
            ),
        ],
        "plans": "PRIVATE_EXPECTED",
        "plays": ["PRIVATE_OTHER_FAN"],
    }


def move(word, guess="", **details):
    return dict(
        dict(
            word=word,
            guess=guess,
            action="guess" if guess else "pass",
            citations=[],
            support="wordplay" if guess else "unknown",
        ),
        **details,
    )


class PlayerTests(unittest.TestCase):
    def test_isolation_letters_and_route(self):
        puzzle = board()
        puzzle["words"][0].update(topic="PRIVATE_TOPIC", source="PRIVATE_SOURCE")
        pack = {
            "excerpts": [{"id": "e1", "text": "The cat slept.", "url": "PRIVATE_URL"}],
            "audit": "PRIVATE_AUDIT",
        }
        requests = []
        replies = iter(
            [
                move(
                    "1A",
                    "cat",
                    support="excerpt",
                    citations=[dict(id="e1", quote="cat slept")],
                ),
                move("2D", "ARK", support="letters", rival="SKI", confidence="medium"),
                move("3A", "FOX"),
                move("4A"),
                move("5A", "RAG"),
            ]
        )

        def ask(role, system, payload):
            self.assertEqual(role, "player")
            serialized = json.dumps(payload)
            self.assertNotIn("PRIVATE_", serialized)
            self.assertNotIn("answer", payload["entries"][0])
            if not requests:
                self.assertNotIn("CAT", serialized)
            requests.append(payload)
            return next(replies)

        result, trace = play(puzzle, "sports_fan", pack, ask)
        self.assertEqual(result["words_solved"], 2)
        self.assertTrue(result["gave_up"])
        self.assertEqual(requests[0]["board"][0], "##...####")
        self.assertEqual(requests[1]["board"][0], "##CAT####")
        self.assertEqual(requests[1]["entries"][0]["mask"], "A..")
        self.assertEqual(trace[1]["donors"], ["1A"])
        self.assertTrue(trace[1]["visible_letters"][0]["rules_out_rival"])
        self.assertEqual(trace[3]["outcome"], "pass")
        self.assertEqual([row["streak"] for row in trace], [0, 0, 1, 2, 3])
        report = compare_route(
            dict(
                order=["2D", "1A", "3A", "4A", "5A", "6A"],
                solves=["1A", "3A", "6A"],
                edges=[["1A", "2D"], ["2D", "1A"], ["1A", "6A"]],
            ),
            trace,
        )
        self.assertFalse(report["opener_match"])
        self.assertEqual(report["planned_edges"], 3)
        self.assertEqual(report["realized_edges"], 1)
        self.assertEqual(
            [edge["status"] for edge in report["edges"]],
            ["realized", "donor_too_late", "target_unreached"],
        )
        self.assertEqual(report["missed_solves"], ["3A", "6A"])
        self.assertEqual(report["unexpected_solves"], ["2D"])
        self.assertEqual(report["entries"]["6A"]["outcome"], "unattempted")

    def test_retry_is_same_turn_and_wrong_guess_never_retried(self):
        requests = []
        responses = iter(
            [
                move(
                    "1A",
                    "CAT",
                    support="excerpt",
                    citations=[dict(id="outside", quote="cat")],
                ),
                move("1A", "BAT"),
                move("2D"),
                move("3A"),
            ]
        )

        def ask(role, system, payload):
            requests.append((system, deepcopy(payload)))
            return next(responses)

        result, trace = play(board(), "sports_fan", {"excerpts": []}, ask)
        self.assertEqual(len(requests), 4)
        self.assertEqual(requests[0][1], requests[1][1])
        self.assertIn("Format correction", requests[1][0])
        self.assertEqual(trace[0]["guess"], "BAT")
        self.assertEqual(trace[0]["outcome"], "wrong")
        self.assertEqual(trace[1]["mask"], "...")
        self.assertTrue(result["gave_up"])

    def test_rejects_two_bad_outputs(self):
        calls = []

        def ask(*args):
            calls.append(args)
            return move("1A", "TOOLONG")

        with self.assertRaisesRegex(ValueError, "after retry"):
            play(board(), "sports_fan", {"excerpts": []}, ask)
        self.assertEqual(len(calls), 2)

    def test_service_failure_propagates_unchanged(self):
        failure = ValueError("service failure")

        def ask(*args):
            raise failure

        with self.assertRaises(ValueError) as raised:
            play(board(), "sports_fan", {"excerpts": []}, ask)
        self.assertIs(raised.exception, failure)


if __name__ == "__main__":
    unittest.main()
