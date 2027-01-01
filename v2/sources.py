"""Collect and freeze public Guardian article snapshots for the V2 experiment."""

import argparse
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from html import escape
from pathlib import Path
from threading import Lock
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import NavigableString, Tag

from daily.news import Story, digest, keys
from daily.recent import ORIGIN, SECTIONS, page, parse, stamp

ROOT = Path(__file__).resolve().parents[1] / "private" / "v2" / "news"
END = date(2026, 12, 21)
DAY_COUNT = 33
TEST_COUNT = 3
MIN_TOPIC = 4
TARGET_TOPIC = 6
LOOKBACK = 80
BLOCKS = {"p", "h2", "h3", "h4", "h5", "h6", "figure", "figcaption"}
KEEP = BLOCKS | {"em", "strong", "b", "i", "mark"}
EXCLUDE = {"aside", "footer", "header", "nav", "script", "style", "form", "noscript"}
OMIT_URL = re.compile(
    r"obituary|live-|murder|rape-|killed|dies-|abuse|death-|quiz|letters-|in-pictures"
)
_RATE_LOCK = Lock()
_LAST_REQUEST = 0.0
_REQUEST_INTERVAL = 0.45


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _request(url):
    global _LAST_REQUEST
    for attempt, delay in enumerate((0, 1, 3)):
        time.sleep(delay)
        with _RATE_LOCK:
            time.sleep(max(0, _REQUEST_INTERVAL - (time.monotonic() - _LAST_REQUEST)))
            _LAST_REQUEST = time.monotonic()
        try:
            return page(url)
        except requests.HTTPError as error:
            status = error.response.status_code if error.response is not None else None
            if attempt == 2 or (status != 429 and (status is None or status < 500)):
                raise
        except requests.RequestException:
            if attempt == 2:
                raise


def _article_urls(index, section, day):
    dated = "/" + section.split("/")[-1] + stamp(day)
    urls = {}
    for link in index.select("a[href]"):
        candidate = urlsplit(urljoin(ORIGIN, link["href"]))
        if (
            candidate.scheme == "https"
            and candidate.netloc == "www.theguardian.com"
            and candidate.path.startswith(dated)
            and not OMIT_URL.search(candidate.path)
        ):
            urls[ORIGIN + candidate.path] = None
    return urls


def _render(node):
    if not isinstance(node, Tag):
        return escape(str(node)) if type(node) is NavigableString else ""
    if node.name in EXCLUDE or node.has_attr("hidden"):
        return ""
    body = "".join(_render(child) for child in node.children)
    return f"<{node.name}>{body}</{node.name}>" if node.name in KEEP else body


def _structure(soup):
    article = (
        soup.select_one('[itemprop="articleBody"], .article-body-commercial-selector')
        or soup.find("article")
        or soup.select_one("#maincontent")
    )
    if article is None:
        return ""
    elements = [
        node
        for node in article.find_all(BLOCKS)
        if not node.find_parent(BLOCKS | EXCLUDE)
    ]
    return "<article>" + "".join(_render(node) for node in elements) + "</article>"


def _story(row, topic, day):
    story = Story(**{key: row[key] for key in Story.__annotations__})
    published = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
    if (
        story.topic != topic
        or story.published_date != day
        or published.tzinfo is None
        or published.astimezone(UTC).date().isoformat() != day
        or digest(asdict(story)) != row["digest"]
    ):
        raise ValueError(f"Snapshot integrity failed for {day} {topic}")
    return story


def _topic_rows(root, day, topic, exclude=()):
    cache = root / "collect" / day / f"{topic}.json"
    prior = _read(cache) if cache.exists() else {}
    articles = prior.get("articles", [])
    errors = prior.get("errors", [])
    attempted = {row["url"] for row in articles} | set(prior.get("attempted", []))
    seen = set()
    usable = 0
    for row in articles:
        row_keys = keys([_story(row, topic, day)])
        if not row_keys.intersection(exclude):
            usable += 1
        seen.update(row_keys)
    if usable >= TARGET_TOPIC or prior.get("exhausted"):
        return articles
    for section in SECTIONS[topic]:
        url = ORIGIN + "/" + section + stamp(day) + "all"
        try:
            index = _request(url)
        except requests.RequestException as error:
            errors.append([section, str(error)[:180]])
            continue
        for candidate in _article_urls(index, section, day):
            if candidate in attempted:
                continue
            attempted.add(candidate)
            try:
                soup = _request(candidate)
                row = parse(soup, candidate, topic, day)
                if row is None:
                    continue
                story_keys = keys([_story(row, topic, day)])
                if story_keys & seen:
                    continue
                row["html"] = _structure(soup)
            except (
                requests.RequestException,
                ValueError,
                KeyError,
                AttributeError,
            ) as error:
                errors.append([candidate, str(error)[:180]])
                continue
            articles.append(row)
            seen.update(story_keys)
            if not story_keys.intersection(exclude):
                usable += 1
            if usable == TARGET_TOPIC:
                break
        if usable == TARGET_TOPIC:
            break
    _save(
        cache,
        {
            "articles": articles,
            "errors": errors,
            "attempted": sorted(attempted),
            "exhausted": usable < TARGET_TOPIC,
        },
    )
    return articles


def _accept(day, rows_by_topic, used):
    selected = []
    selected_keys = set()
    counts = {}
    for topic, rows in rows_by_topic.items():
        count = 0
        for row in rows:
            story = _story(row, topic, day)
            row_keys = keys([story])
            if row_keys & (used | selected_keys):
                continue
            selected.append(row)
            selected_keys.update(row_keys)
            count += 1
            if count == TARGET_TOPIC:
                break
        counts[topic] = count
    return selected, counts


def fetch(root=ROOT):
    """Freeze the latest 33 eligible days ending December 21, 2026."""
    root = Path(root)
    if (root / "manifest.json").exists():
        print(f"Already frozen: {len(list(snapshots(root)))} days", flush=True)
        return
    used = set()
    entries = []
    with ThreadPoolExecutor(max_workers=len(SECTIONS)) as executor:
        for offset in range(LOOKBACK):
            day = (END - timedelta(days=offset)).isoformat()
            futures = {
                topic: executor.submit(_topic_rows, root, day, topic, used)
                for topic in SECTIONS
            }
            rows_by_topic = {
                topic: future.result() for topic, future in futures.items()
            }
            rows, counts = _accept(day, rows_by_topic, used)
            # A story may appear in two sections on the same date. Continue each
            # affected section with the other topics' selections excluded.
            for topic, count in counts.items():
                if count >= TARGET_TOPIC:
                    continue
                other = [
                    _story(row, row["topic"], day)
                    for row in rows
                    if row["topic"] != topic
                ]
                rows_by_topic[topic] = _topic_rows(root, day, topic, used | keys(other))
            rows, counts = _accept(day, rows_by_topic, used)
            keep = min(counts.values()) >= MIN_TOPIC
            print(
                f"{day} {'kept' if keep else 'skipped'} {counts} ({len(entries) + keep}/{DAY_COUNT})",
                flush=True,
            )
            if not keep:
                continue
            used.update(keys(_story(row, row["topic"], day) for row in rows))
            _save(root / "days" / f"{day}.json", rows)
            entries.append({"date": day, "counts": counts, "digest": digest(rows)})
            if len(entries) == DAY_COUNT:
                break
    if len(entries) != DAY_COUNT:
        raise RuntimeError(f"Found {len(entries)} eligible days in {LOOKBACK} days")
    entries.reverse()
    manifest = {
        "version": 1,
        "end": END.isoformat(),
        "days": entries,
        "test_dates": [entry["date"] for entry in entries[-TEST_COUNT:]],
    }
    _save(root / "manifest.json", manifest)
    list(snapshots(root))
    print(
        f"Frozen {DAY_COUNT} days from {entries[0]['date']} through {entries[-1]['date']}",
        flush=True,
    )


def snapshots(root=ROOT):
    """Yield (ISO date, ordered Story list, structural HTML keyed by URL)."""
    root = Path(root)
    manifest = _read(root / "manifest.json")
    dates = [entry["date"] for entry in manifest["days"]]
    if (
        manifest["version"] != 1
        or manifest["end"] != END.isoformat()
        or len(set(dates)) != DAY_COUNT
        or dates != sorted(dates)
        or any(date.fromisoformat(day) > END for day in dates)
        or manifest["test_dates"] != dates[-TEST_COUNT:]
    ):
        raise ValueError("Frozen manifest failed validation")
    seen = set()
    for entry in manifest["days"]:
        day = entry["date"]
        rows = _read(root / "days" / f"{day}.json")
        if digest(rows) != entry["digest"]:
            raise ValueError(f"Frozen snapshot digest mismatch for {day}")
        counts = Counter(row["topic"] for row in rows)
        if (
            counts != entry["counts"]
            or set(counts) != set(SECTIONS)
            or any(not MIN_TOPIC <= count <= TARGET_TOPIC for count in counts.values())
        ):
            raise ValueError(f"Frozen snapshot coverage mismatch for {day}")
        stories = []
        html_by_url = {}
        for row in rows:
            story = _story(row, row["topic"], day)
            story_keys = keys([story])
            if story_keys & seen:
                raise ValueError(f"Duplicate frozen story on {day}")
            seen.update(story_keys)
            stories.append(story)
            if row["html"]:
                html_by_url[story.url] = row["html"]
        yield day, stories, html_by_url


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["fetch"])
    cli.add_argument("--root", type=Path, default=ROOT)
    fetch(cli.parse_args().root)
