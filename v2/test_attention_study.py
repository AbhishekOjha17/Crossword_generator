import unittest

from daily.news import Story
from v2.attention_study import markdown, measure, summarize


class AttentionStudyTests(unittest.TestCase):
    def test_whole_word_permissions_and_pack_controls(self):
        day = "2026-12-22"
        boards = [
            dict(
                news_date=day,
                words=[dict(answer=word) for word in ("ARC", "CAT", "DOG")],
            )
        ]
        snapshots = [
            Story(
                "https://example.com/sport",
                day,
                "sports",
                "Cat",
                "Archive headline recollection.\nARC in a paragraph.",
            ),
            Story(
                "https://example.com/film",
                day,
                "entertainment",
                "An unrelated headline",
                "Dog in a paragraph.",
            ),
        ]
        rows = measure(boards, lambda date, seen: snapshots, len, seeds=(0, 1))
        by_persona = {
            persona: summarize([row for row in rows if row["persona"] == persona])
            for persona in ("sports_fan", "entertainment_fan", "current_affairs_fan")
        }
        self.assertEqual(by_persona["sports_fan"]["full"]["mentioned_answers"], 4)
        self.assertEqual(by_persona["entertainment_fan"]["full"]["eligible_answers"], 4)
        self.assertEqual(
            by_persona["current_affairs_fan"]["full"]["eligible_answers"], 2
        )
        self.assertEqual(by_persona["sports_fan"]["none"]["mentioned_answers"], 0)
        self.assertTrue(all(row["retained_tokens"] <= row["cap"] for row in rows))
        report = markdown(dict(conditions=summarize(rows)))
        self.assertIn("whole-word", report)
        self.assertNotIn("ARC in a paragraph", report)

    def test_substring_does_not_count(self):
        day = "2026-12-22"
        rows = measure(
            [dict(news_date=day, words=[dict(answer="ARC")])],
            lambda date, seen: [
                Story("https://example.com/sport", day, "sports", "Archives", "March")
            ],
            len,
            seeds=(0,),
        )
        stats = summarize(rows)
        self.assertEqual(stats["full"]["eligible_answers"], 0)
        self.assertIsNone(stats["full"]["eligible_mention_rate"])


if __name__ == "__main__":
    unittest.main()
