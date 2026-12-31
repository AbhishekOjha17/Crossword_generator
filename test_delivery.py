import copy
import unittest

from daily.delivery import ROOT, audit, check_board, local, recount, york_probe


class SubmissionTests(unittest.TestCase):
    def test_results(self):
        boards, totals = audit()
        self.assertEqual(
            [recount(b) for b in boards], [[6, 7, 6], [6, 6, 6], [6, 6, 6]]
        )
        self.assertEqual(
            totals, dict(adaptive=2, editorial=1, first_update=3, visibility=3)
        )

    def test_corrupt_grid_and_date(self):
        b = copy.deepcopy(audit()[0][0])
        b["words"][0]["source"]["published_date"] = "2026-12-01"
        with self.assertRaisesRegex(ValueError, "source"):
            check_board(b)
        b["grid"][0] = "#########"
        with self.assertRaisesRegex(ValueError, "Grid"):
            check_board(b)

    def test_missing_guess_or_wrong_count(self):
        b = audit()[0][0]
        b["plays"][0]["words_solved"] = 8
        with self.assertRaises(ValueError):
            recount(b)
        b["plays"][0]["attempts"].pop(0)
        with self.assertRaisesRegex(ValueError, "order"):
            recount(b)

    @unittest.skipUnless(
        (ROOT / "private/december/final/comparison.json").is_file(),
        "Private run absent",
    )
    def test_original_release(self):
        boards, _ = audit()
        local(boards)
        self.assertEqual(york_probe(boards[0]), ["YORK", "YORK", "YEOH"])
