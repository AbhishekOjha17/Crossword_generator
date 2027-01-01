"""Rebuild missing fast-study snapshots from the pinned public article URLs."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

from daily import recent
from daily.news import Story, digest


MANIFEST = Path(__file__).with_suffix(".json")


def _verify(articles, expected, day, topic):
    actual = []
    for row in articles:
        story = {field: row[field] for field in Story.__annotations__}
        if story["published_date"] != day or story["topic"] != topic:
            raise ValueError(f"Snapshot date or topic mismatch for {row['url']}")
        fingerprint = digest(story)
        if fingerprint != row["digest"]:
            raise ValueError(f"Snapshot integrity mismatch for {row['url']}")
        actual.append({"url": story["url"], "digest": fingerprint})
    if actual != expected:
        raise ValueError(f"Snapshot differs from the frozen manifest for {day} {topic}")


def _verify_cached(path, expected, day, topic):
    snapshot = json.loads(path.read_text(encoding="utf8"))
    _verify(snapshot["articles"], expected, day, topic)


def _download(path, expected, day, topic):
    if path.exists():
        _verify_cached(path, expected, day, topic)
        return

    articles = []
    for item in expected:
        url = item["url"]
        row = recent.parse(recent.page(url), url, topic, day)
        if row is None or row["digest"] != item["digest"]:
            raise ValueError(f"Guardian article differs from its frozen snapshot for {url}")
        articles.append(row)
    _verify(articles, expected, day, topic)

    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        pending = Path(temporary.name)
    try:
        pending.write_text(
            json.dumps({"articles": articles, "errors": []}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf8",
        )
        try:
            # Windows rename fails when the destination exists. POSIX rename replaces it.
            if os.name == "nt":
                pending.rename(path)
            else:
                os.link(pending, path)
        except FileExistsError:
            _verify_cached(path, expected, day, topic)
    finally:
        pending.unlink(missing_ok=True)


def ensure():
    """Verify existing inputs and fetch only the absent date/topic snapshots."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    missing = []
    for day, topics in manifest.items():
        for topic, expected in topics.items():
            path = recent.CACHE / day / f"{topic}.json"
            if path.exists():
                _verify_cached(path, expected, day, topic)
            else:
                missing.append((path, expected, day, topic))

    if missing:
        with ThreadPoolExecutor(max_workers=3) as executor:
            jobs = [executor.submit(_download, *snapshot) for snapshot in missing]
            for job in jobs:
                job.result()


if __name__ == "__main__":
    ensure()
