import json
import unittest

from daily.news import Story
from v2.memory import blocks, build_pack


def story(title, body, *, url="https://example.test/sports", topic="sports"):
    return Story(
        url=url, published_date="2026-01-01", topic=topic, title=title, body=body
    )


class MemoryTests(unittest.TestCase):
    def test_html_order_and_fallback(self):
        source = story("The main headline", "Unneeded flat backup")
        html = """
            <article><header><h1>The main headline</h1></header>
            <h2>A section</h2><p>A <strong>new</strong> fact.</p>
            <figure><img src="test"><figcaption><p>A caption.</p></figcaption></figure>
            <p>Following the figure.</p><p>A third paragraph.</p><p>A fourth paragraph.</p>
            <aside><p>Excluded related story</p></aside></article>
        """
        extracted = blocks([source], {source.url: html})
        self.assertEqual(
            [block["kind"] for block in extracted],
            [
                "headline",
                "heading",
                "paragraph",
                "caption",
                "paragraph",
                "paragraph",
                "paragraph",
            ],
        )
        self.assertEqual(extracted[2]["text"], "A new fact.")
        self.assertTrue(extracted[2]["emphasized"])
        self.assertTrue(extracted[4]["near_figure"])
        self.assertTrue(all(block["layout"] == "unknown" for block in extracted))
        self.assertEqual(len({block["id"] for block in extracted}), len(extracted))
        weighted = build_pack(extracted, "sports_fan", 2, fatigue=0)
        self.assertEqual(
            [row["probability"] for row in weighted["audit"]],
            [0.95, 0.9, 0.75, 0.75, 0.75, 0.45, 0.25],
        )
        fallback = blocks([source], {source.url: "<article></article>"})
        self.assertEqual(fallback[1]["text"], "Unneeded flat backup")
        self.assertIsNone(fallback[1]["emphasized"])

    def test_privacy_and_match_across_hidden_body_changes(self):
        local = story("Home headline", "Home body")
        other = story(
            "Away headline",
            "Secret body",
            url="https://example.test/private",
            topic="entertainment",
        )
        html = "<article><h2>Secret heading</h2><figure><figcaption>Secret caption</figcaption></figure></article>"
        extracted = blocks([local, other], {other.url: html})
        changed = blocks([local, other], {other.url: html.replace("Secret", "Changed")})
        pack = build_pack(extracted, "sports_fan", 2, mode="full")
        self.assertEqual(pack, build_pack(changed, "sports_fan", 2, mode="full"))
        self.assertEqual(
            [row["text"] for row in pack["excerpts"]],
            ["Home headline", "Home body", "Away headline"],
        )
        self.assertEqual(len(pack["audit"]), 3)
        self.assertNotIn("Secret", json.dumps(pack))
        self.assertNotIn("example.test", json.dumps(pack))

    def test_cap_counts_exact_join_and_keeps_order(self):
        sources = [
            story("AAA", "Whole paragraph that will not fit.\n\nX"),
            story("BBB", "Y", url="https://example.test/two"),
        ]
        extracted = blocks(sources)

        def count(value):
            return len(value) + value.count("\n") * 3

        result = build_pack(
            extracted, "sports_fan", 20, fraction=0.14, mode="lead", counter=count
        )
        self.assertEqual(
            result["cap"],
            int(0.14 * count("\n".join(row["text"] for row in extracted))),
        )
        self.assertEqual([row["text"] for row in result["excerpts"]], ["AAA", "Y"])
        self.assertEqual(result["tokens"], count("AAA\nY"))
        self.assertLessEqual(result["tokens"], result["cap"])
        self.assertEqual(
            result,
            build_pack(
                extracted, "sports_fan", 20, fraction=0.14, mode="lead", counter=count
            ),
        )
        self.assertEqual(
            build_pack(extracted, "sports_fan", 20, mode="none")["excerpts"], []
        )

    def test_repeat_opportunity_and_fatigue_are_independent(self):
        extracted = blocks([story("Main headline", "Same fact\nSame fact\nFresh fact")])
        for seed in range(100):
            neutral = build_pack(
                extracted, "sports_fan", seed, fraction=1, fatigue=0, repeat=False
            )
            extra = build_pack(
                extracted, "sports_fan", seed, fraction=1, fatigue=0, repeat=True
            )
            if not extra["audit"][1]["noticed"] and extra["audit"][2]["noticed"]:
                self.assertFalse(neutral["audit"][2]["noticed"])
                self.assertEqual(neutral["audit"][3], extra["audit"][3])
                break
        else:
            self.fail("No seed exercised a successful second exposure")
        for seed in range(100):
            neutral = build_pack(
                extracted, "sports_fan", seed, fraction=1, fatigue=0, repeat=False
            )
            fatigue = build_pack(
                extracted, "sports_fan", seed, fraction=1, fatigue=1, repeat=False
            )
            if neutral["audit"][2]["recognized_duplicate"]:
                self.assertTrue(fatigue["audit"][2]["left_after"])
                self.assertFalse(fatigue["audit"][3]["reached"])
                self.assertTrue(neutral["audit"][3]["reached"])
                self.assertEqual(
                    [row["text"] for row in fatigue["excerpts"]].count("Same fact"), 1
                )
                break
        else:
            self.fail("No seed exercised fatigue after a recognized duplicate")


if __name__ == "__main__":
    unittest.main()
