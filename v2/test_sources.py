import json
import unittest
from contextlib import redirect_stdout
from dataclasses import asdict
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bs4 import BeautifulSoup

from daily.news import Story, digest
from v2 import sources
from v2.memory import blocks


def make_row(day, topic, index):
    name = f"{day}-{topic}-{index}"
    story = Story(
        f"{sources.ORIGIN}/{name}", day, topic, f"Headline {name}", f"Text {name}"
    )
    return {
        **asdict(story),
        "timestamp": f"{day}T22:10:00Z",
        "digest": digest(asdict(story)),
        "html": f"<article><h2>Section {name}</h2><p>Text {name}</p></article>",
    }


class SourceTests(unittest.TestCase):
    def test_url_filter_and_sanitized_structural_html(self):
        soup = BeautifulSoup(
            """
            <article>
                <h2>Read &amp; remember</h2>
                <p>A <strong class="noise">major</strong> story.</p>
                <figure><img src="ignore.jpg"><figcaption>Some caption</figcaption></figure>
                <p>Next block.</p>
                <aside><p>Related copy.</p></aside>
                <script>window.state = 'not retained'</script>
            </article>
            <a href="/sport/2026/dec/21/dated?utm=abc#part">Article</a>
            <a href="https://www.theguardian.com/sport/2026/dec/21/dated">Duplicate</a>
            <a href="/sport/2026/dec/20/older">Older</a>
            <a href="https://other.test/sport/2026/dec/21/foreign">External</a>
        """,
            "html.parser",
        )
        self.assertEqual(
            list(sources._article_urls(soup, "sport", "2026-12-21")),
            [f"{sources.ORIGIN}/sport/2026/dec/21/dated"],
        )
        html = sources._structure(soup)
        self.assertEqual(
            html,
            "<article><h2>Read &amp; remember</h2>"
            "<p>A <strong>major</strong> story.</p><figure>"
            "<figcaption>Some caption</figcaption></figure><p>Next block.</p></article>",
        )
        example = make_row("2026-12-21", "sports", 1)
        story = sources._story(example, "sports", "2026-12-21")
        extracted = blocks([story], {story.url: html})
        self.assertTrue(extracted[2]["emphasized"])
        self.assertTrue(extracted[4]["near_figure"])

    def test_freeze_orders_dates_skips_low_coverage_and_checks_integrity(self):
        skipped = (sources.END - timedelta(days=1)).isoformat()

        def collect(root, day, topic, exclude):
            count = 3 if day == skipped and topic == "sports" else 5
            rows = [make_row(day, topic, i) for i in range(count)]
            if topic == "sports":
                rows.append(rows[0])
            return rows

        with TemporaryDirectory() as area:
            root = Path(area)
            with (
                patch.object(sources, "_topic_rows", side_effect=collect),
                redirect_stdout(StringIO()),
            ):
                sources.fetch(root)
            snapshots = list(sources.snapshots(root))
            days = [day for day, _, _ in snapshots]
            self.assertEqual(len(days), sources.DAY_COUNT)
            self.assertEqual(days, sorted(days))
            self.assertEqual(days[-1], sources.END.isoformat())
            self.assertNotIn(skipped, days)
            self.assertEqual(len(snapshots[0][1]), 15)
            self.assertEqual(len(snapshots[0][2]), 15)
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["test_dates"], days[-3:])
            with (
                patch.object(sources, "_topic_rows", side_effect=AssertionError),
                redirect_stdout(StringIO()),
            ):
                sources.fetch(root)
            path = root / "days" / f"{days[0]}.json"
            rows = sources._read(path)
            rows[0]["html"] += "<p>tampered</p>"
            sources._save(path, rows)
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                list(sources.snapshots(root))

    def test_timestamp_is_verified_in_utc(self):
        row = make_row("2026-12-21", "sports", 0)
        row["timestamp"] = "2026-12-22T01:00:00+02:00"
        self.assertEqual(
            sources._story(row, "sports", "2026-12-21").published_date, "2026-12-21"
        )
        row["timestamp"] = "2026-12-21T23:00:00-02:00"
        with self.assertRaisesRegex(ValueError, "integrity"):
            sources._story(row, "sports", "2026-12-21")

    def test_refills_cached_topic_after_cross_date_duplicate(self):
        day = "2026-12-21"
        topic = "sports"
        existing = [make_row(day, topic, i) for i in range(6)]
        duplicate = sources._story(existing[0], topic, day)
        replacement = make_row(day, topic, 6)
        replacement["url"] = f"{sources.ORIGIN}/sport/2026/dec/21/replacement"
        replacement_story = Story(
            **{key: replacement[key] for key in Story.__annotations__}
        )
        replacement["digest"] = digest(asdict(replacement_story))
        index = BeautifulSoup(
            f'<a href="{replacement["url"]}">Replacement</a>', "html.parser"
        )
        article = BeautifulSoup(replacement["html"], "html.parser")
        with TemporaryDirectory() as area:
            root = Path(area)
            path = root / "collect" / day / "sports.json"
            sources._save(path, {"articles": existing, "errors": []})
            with (
                patch.object(sources, "_request", side_effect=[index, article]),
                patch.object(sources, "parse", return_value=replacement),
            ):
                rows = sources._topic_rows(root, day, topic, sources.keys([duplicate]))
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[-1]["url"], replacement["url"])
            with patch.object(sources, "_request", side_effect=AssertionError):
                self.assertEqual(
                    sources._topic_rows(root, day, topic, sources.keys([duplicate])),
                    rows,
                )


if __name__ == "__main__":
    unittest.main()
