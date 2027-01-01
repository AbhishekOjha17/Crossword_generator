"""Seeded simulated attention and exact-excerpt memory for independent readers."""

import hashlib
import json
import math
import random
from collections import defaultdict, deque

from bs4 import BeautifulSoup

TOPICS = {"sports", "entertainment", "current_affairs"}
MODES = {"weighted", "uniform", "lead", "full", "none"}
BLOCK_TAGS = {"p", "h2", "h3", "h4", "h5", "h6", "figcaption", "figure"}
EMPHASIS_TAGS = {"b", "strong", "i", "em", "mark"}


def _digest(value):
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _visible_text(node):
    return " ".join(node.get_text().split())


def _html_blocks(html):
    soup = BeautifulSoup(html, "html.parser")
    article = (
        soup.select_one('[itemprop="articleBody"], .article-body-commercial-selector')
        or soup.find("article")
        or soup.find("main")
        or soup
    )
    for excluded in article.select(
        "aside, footer, header, nav, script, style, [hidden]"
    ):
        excluded.decompose()
    tags = []
    for node in article.find_all(BLOCK_TAGS):
        if node.name == "p" and node.find_parent(["figure", "figcaption"]):
            continue
        tags.append(node)
    for index, node in enumerate(tags):
        if node.name == "figure":
            continue
        text = _visible_text(node)
        if not text:
            continue
        kind = {"p": "paragraph", "figcaption": "caption"}.get(node.name, "heading")
        nearby = tags[max(0, index - 1) : index] + tags[index + 1 : index + 2]
        yield {
            "text": text,
            "kind": kind,
            "emphasized": node.find(EMPHASIS_TAGS) is not None,
            "near_figure": any(tag.name in {"figure", "figcaption"} for tag in nearby),
            "source": "html",
            "layout": "unknown",
        }


def _flat_blocks(body):
    # Flattened snapshots may have line breaks, but provide no semantic layout.
    for line in body.splitlines():
        if line.strip():
            yield {
                "text": line.strip(),
                "kind": "paragraph",
                "emphasized": None,
                "near_figure": None,
                "source": "flat",
                "layout": "unknown",
            }


def blocks(stories, html_by_url=None):
    """Extract source-ordered blocks with opaque, snapshot-local span IDs."""
    html_by_url = html_by_url or {}
    result = []
    for story_index, story in enumerate(stories):
        title = {
            "text": story.title.strip(),
            "kind": "headline",
            "emphasized": None,
            "near_figure": None,
            "source": "title",
            "layout": "unknown",
        }
        html = html_by_url.get(story.url)
        body = list(_html_blocks(html)) if html else []
        if not body:
            body = list(_flat_blocks(story.body))
        paragraph_index = 0
        for index, block in enumerate([title, *body]):
            if not block["text"]:
                continue
            if block["kind"] == "paragraph":
                paragraph_index += 1
            result.append(
                {
                    **block,
                    "id": _digest([story_index, story.url, index, block["text"]]),
                    "topic": story.topic,
                    "url": story.url,
                    "story_index": story_index,
                    "paragraph_index": paragraph_index
                    if block["kind"] == "paragraph"
                    else None,
                }
            )
    return result


def estimate_tokens(text):
    """Offline token proxy: one unit per four UTF-8 bytes, rounded up."""
    return (len(text.encode("utf-8")) + 3) // 4


def _probability(block):
    kind = block["kind"]
    if kind == "headline":
        return 0.95
    if kind == "heading":
        return 0.90
    if kind == "caption" or block.get("emphasized") or block.get("near_figure"):
        return 0.75
    position = block.get("paragraph_index") or 1
    if position == 1:
        return 0.70
    if position <= 3:
        return 0.45
    return 0.25


def _fact_key(text):
    # Exact textual repetition with whitespace and case normalized.
    return " ".join(text.casefold().split())


def build_pack(
    blocks,
    persona,
    seed,
    *,
    fraction=0.12,
    mode="weighted",
    fatigue=0.15,
    repeat=True,
    counter=None,
):
    """Select intact eligible excerpts using a matched draw per source block."""
    topic = persona.removesuffix("_fan")
    if topic not in TOPICS:
        raise ValueError(f"Unknown reader persona {persona!r}")
    if mode not in MODES:
        raise ValueError(f"Unknown memory mode {mode!r}")
    if not 0 <= fraction <= 1 or not 0 <= fatigue <= 1:
        raise ValueError("fraction and fatigue must lie between 0 and 1")
    count = estimate_tokens if counter is None else counter
    eligible = [
        block
        for block in blocks
        if block["kind"] == "headline" or block["topic"] == topic
    ]
    eligible_tokens = count("\n".join(block["text"] for block in eligible))
    effective_fraction = {"none": 0, "full": 1}.get(mode, fraction)
    cap = math.floor(eligible_tokens * effective_fraction)
    rng = random.Random(seed)
    seen = set()
    remembered = set()
    stopped = set()
    queues = defaultdict(deque)
    audit = []

    for index, block in enumerate(eligible):
        notice_draw, continue_draw = rng.random(), rng.random()
        story = block.get("story_index", block["url"])
        fact = _fact_key(block["text"])
        duplicate = fact in seen
        reached = story not in stopped and mode != "none"
        probability = _probability(block)
        if mode == "uniform":
            probability = 0.50
        elif mode == "lead":
            probability = float(
                block["kind"] == "headline" or block.get("paragraph_index") == 1
            )
        elif mode in {"full", "none"}:
            probability = float(mode == "full")
        can_retry = repeat or not duplicate or mode not in {"weighted", "uniform"}
        noticed = reached and can_retry and notice_draw < probability
        recognized = reached and duplicate and fact in remembered
        if reached:
            seen.add(fact)
        if noticed and fact not in remembered:
            queues[story].append(index)
            remembered.add(fact)
        left = (
            mode in {"weighted", "uniform"} and recognized and continue_draw < fatigue
        )
        if left:
            stopped.add(story)
        audit.append(
            {
                "id": block["id"],
                "probability": probability,
                "reached": reached,
                "noticed": noticed,
                "duplicate": duplicate,
                "recognized_duplicate": recognized,
                "left_after": left,
                "retained": False,
            }
        )

    # Give each story a turn before any story gets a second excerpt.
    story_order = list(queues)
    if mode in {"weighted", "uniform"}:
        rng.shuffle(story_order)
    selected = []
    while story_order:
        next_order = []
        for story in story_order:
            index = queues[story].popleft()
            trial = sorted([*selected, index])
            if count("\n".join(eligible[i]["text"] for i in trial)) <= cap:
                selected = trial
                audit[index]["retained"] = True
            if queues[story]:
                next_order.append(story)
        story_order = next_order

    excerpts = [{key: eligible[i][key] for key in ("id", "text")} for i in selected]
    return {
        "excerpts": excerpts,
        "audit": audit,
        "tokens": count("\n".join(excerpt["text"] for excerpt in excerpts)),
        "cap": cap,
        "eligible_tokens": eligible_tokens,
        "counter": "utf8_bytes_div_4" if counter is None else "supplied",
        "fingerprint": _digest(excerpts),
        "mode": mode,
        "seed": seed,
        "fraction": effective_fraction,
        "fatigue": fatigue,
        "repeat": repeat,
    }
