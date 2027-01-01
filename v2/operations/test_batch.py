import json
import unittest

from daily.news import Story
from v2.operations.batch import play


def entry(word, answer, *, row=1, col=1, direction="across", clue="___ made headlines"):
    return dict(id=word, answer=answer, row=row, col=col, direction=direction, clue=clue,
                creator_metadata="hidden creator data")


class BatchPlayerTest(unittest.TestCase):
    def test_permission_and_public_payload(self):
        stories = [
            Story("sports", "2025-01-01", "sports", "Season report",
                  "Sparrows won the final in York."),
            Story("entertainment", "2025-01-01", "entertainment", "Drama opened in York",
                  "Falcon won the final in York."),
        ]
        puzzle = dict(words=[entry("1A", "SPARROWS", clue="___ won the final in York.")],
                      grid=["NO RAW GRID"])

        def ask(role, system, payload):
            self.assertEqual(role, "player")
            self.assertEqual(payload["persona"], "sports_fan")
            self.assertEqual(payload["excerpts"], ["Sparrows won the final in York."])
            self.assertNotIn("answer", payload["entries"][0])
            self.assertNotIn("hidden creator data", json.dumps(payload))
            self.assertNotIn("NO RAW GRID", json.dumps(payload))
            return {"1A": ["sparrows"]}

        result, trace = play(puzzle, stories, "sports_fan", ask)
        self.assertEqual(result["words_solved"], 1)
        self.assertEqual(trace[0]["candidates"], ["SPARROWS"])

    def test_crossing_changes_ranked_guess_and_turn_order(self):
        puzzle = dict(words=[entry("1A", "CAT"), entry("2A", "DOG", row=5),
                             entry("3D", "ARM", col=2, direction="down")])
        calls = []

        def ask(*args):
            calls.append(args)
            return {"1A": ["CAT"], "2A": ["DOG"], "3D": ["BOW", "ARM"]}

        result, trace = play(puzzle, [], "sports_fan", ask)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["words_solved"], 3)
        self.assertEqual([row["word"] for row in trace], ["1A", "3D", "2A"])
        self.assertEqual(trace[1]["mask"], "A..")
        self.assertEqual(trace[1]["guess"], "ARM")

    def test_empty_candidates_consume_misses_and_correct_guesses_reset_streak(self):
        puzzle = dict(words=[entry(str(i), "CAT", row=i) for i in range(8)])

        def ask(*args):
            return {str(i): ["CAT"] if i == 2 else [] for i in range(8)}

        result, trace = play(puzzle, [], "sports_fan", ask)
        self.assertTrue(result["gave_up"])
        self.assertEqual(result["words_solved"], 1)
        self.assertEqual([row["streak"] for row in trace], [1, 2, 0, 1, 2, 3])
        self.assertEqual(trace[-1]["guess"], "")

    def test_one_format_correction(self):
        puzzle = dict(words=[entry("1A", "CAT")])
        calls = []

        def ask(role, system, payload):
            calls.append(system)
            return {"1A": ["CATS"] if len(calls) == 1 else ["CAT"]}

        result, _ = play(puzzle, [], "sports_fan", ask)
        self.assertEqual(result["words_solved"], 1)
        self.assertEqual(len(calls), 2)
        self.assertIn("Format correction", calls[1])

    def test_persistent_bad_format_stops_after_second_request(self):
        puzzle = dict(words=[entry("1A", "CAT")])
        calls = []

        def ask(*args):
            calls.append(args)
            return None

        with self.assertRaisesRegex(ValueError, "Invalid player output after retry"):
            play(puzzle, [], "sports_fan", ask)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
