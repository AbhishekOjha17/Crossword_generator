import json
import re
import unittest

from v2.dashboard import render


class DashboardTest(unittest.TestCase):
    def test_report_round_trips_with_no_script_injection(self):
        unsafe = '</script><script>alert("injected")</script>&Résumé'
        report = {
            "label": unsafe,
            "simulated": True,
            "rounds": [
                {"day": "2027-01-01", "scores": [5, 6, 5], "review": {"reason": unsafe}}
            ],
            "tests": [{"day": "2027-02-01", "arm": unsafe, "scores": [5, 6, 5]}],
        }
        page = render(report)
        self.assertNotIn(unsafe, page)
        self.assertNotIn("<script>alert", page)
        match = re.search(r'id="report-data">(.*?)</script>', page, re.DOTALL)
        self.assertIsNotNone(match)
        payload = json.loads(match.group(1))
        self.assertEqual(payload["v2"], report)
        self.assertEqual(
            [scores for _, scores in payload["v1"]],
            [[8, 7, 7], [6, 5, 5], [6, 6, 6], [6, 6, 6], [6, 6, 6]],
        )

    def test_empty_report_preserves_missing_results(self):
        page = render(
            {"label": "Pending", "simulated": False, "rounds": [], "tests": []}
        )
        self.assertIn('"rounds": [], "tests": []', page)
        self.assertIn("No training rounds recorded.", page)
        self.assertIn("No frozen test results recorded.", page)
        self.assertNotRegex(page, r"<(?:script|link)\b[^>]+(?:src|href)=")


if __name__ == "__main__":
    unittest.main()
