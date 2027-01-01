"""Physical, lexical and provenance checks kept independent of model judgment."""

import re
from collections import Counter
from datetime import date
from itertools import combinations

from daily.news import TOPICS
from daily.player import LIMITS, coords

from .creator import check_clues


def contains(text, answer):
    return bool(
        re.search(
            r"(?<![A-Za-z])" + re.escape(answer) + r"(?![A-Za-z])", text, re.IGNORECASE
        )
    )


def exposure(entries, packs, source, puzzle):
    urls = {w["id"]: w["source"]["url"] for w in puzzle["words"]}
    result = {}
    for fan, pack in packs.items():
        by_id = {s["id"]: s for s in source}
        tags = result[fan] = {}
        for item in entries:
            key = item["id"]
            access = (
                "headline"
                if item["depth"] == "headline"
                else "own body"
                if item["topic"] + "_fan" == fan
                else "other body"
            )
            kept = [
                by_id[x["id"]]
                for x in pack["excerpts"]
                if contains(x["text"], item["answer"])
            ]
            tags[key] = dict(
                access=access,
                retained=bool(kept),
                source_retained=any(
                    s["url"] == urls[key] and item["span"] in s["text"] for s in kept
                ),
                mention_count=len(kept),
                other_story_count=sum(s["url"] != urls[key] for s in kept),
            )
    return result


def link_evidence(words, entries):
    """Only count letters that discriminate a recorded same-length blind alternative."""
    rivals = {x["id"]: x.get("blind", "") for x in entries}
    links = []
    for x, y in combinations(words, 2):
        for donor, target in [(x, y), (y, x)]:
            rival = rivals[target["id"]]
            if not rival or len(rival) != len(target["answer"]):
                continue
            for i, cell in enumerate(coords(target)):
                ch = target["answer"][i]
                if cell in coords(donor) and rival[i] != ch:
                    links.append(
                        dict(
                            donor=donor["id"],
                            target=target["id"],
                            letter=ch,
                            position=i + 1,
                            rival=rival,
                        )
                    )
    return links


def describe(puzzle, entries, controls, plans):
    links = link_evidence(puzzle["words"], entries)
    edge_sets = {p: {tuple(z) for z in row["edges"]} for p, row in plans.items()}
    useful = [
        x
        for x in links
        if any((x["donor"], x["target"]) in edges for edges in edge_sets.values())
    ]
    return dict(
        requested=controls,
        achieved=dict(
            headlines=sum(x["depth"] == "headline" for x in entries),
            direct_assigned=sum(x.get("style") == "direct" for x in entries),
            details=dict(
                Counter(x["topic"] for x in entries if x["depth"] != "headline")
            ),
            useful_planned_links=len(useful),
        ),
        distinguishing_letters=links,
    )


def verify(puzzle, entries, stories):
    """A self-contained independent check, including when the assignment tool is absent."""
    grid = puzzle["grid"]
    words = puzzle["words"]
    date.fromisoformat(puzzle["news_date"])
    if len(grid) != 9 or any(not re.fullmatch("[A-Z#]{9}", line) for line in grid):
        raise ValueError("Bad grid dimensions")
    if len(words) != 8 or len(entries) != 8 or len({w["answer"] for w in words}) != 8:
        raise ValueError("Need eight unique fills")
    if len({w["source"]["url"] for w in words}) != 8:
        raise ValueError("Need eight unique articles")
    sources = {s.url: s for s in stories}
    expected = {w["id"]: w for w in entries}
    if len(expected) != 8 or set(expected) != {x["id"] for x in words}:
        raise ValueError("Duplicate or missing IDs")
    check_clues({w["id"]: w["clue"] for w in words}, entries)
    cells = {
        (r, c): ch
        for r, line in enumerate(grid, 1)
        for c, ch in enumerate(line, 1)
        if ch != "#"
    }
    todo = [next(iter(cells), None)]
    seen = set()
    while todo:
        cell = todo.pop()
        if cell not in cells or cell in seen:
            continue
        seen.add(cell)
        r, c = cell
        todo.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
    if seen != set(cells):
        raise ValueError("Disconnected grid")
    actual = {}
    number = 0
    for r, c in cells:
        starts = []
        for dr, dc, axis in [(0, 1, "across"), (1, 0, "down")]:
            if (r - dr, c - dc) in cells or (r + dr, c + dc) not in cells:
                continue
            a, b = r, c
            answer = ""
            while (a, b) in cells:
                answer += cells[a, b]
                a += dr
                b += dc
            starts.append((axis, answer))
        if starts:
            number += 1
            for axis, answer in starts:
                actual[str(number) + axis[0].upper()] = (r, c, axis, answer)
    if actual != {
        w["id"]: (w["row"], w["col"], w["direction"], w["answer"]) for w in words
    }:
        raise ValueError("Grid disagrees with entries")
    for w in words:
        e = expected[w["id"]]
        s = sources[w["source"]["url"]]
        if (
            s.source() != w["source"]
            or s.topic not in TOPICS
            or s.topic != w["topic"]
            or s.published_date != puzzle["news_date"]
            or w["answer"] != e["answer"]
            or e["topic"] != s.topic
            or e["clue"] != w["clue"]
            or e["span"] not in (s.title if e["depth"] == "headline" else s.body)
            or not contains(e["span"], w["answer"])
        ):
            raise ValueError("Unsupported source mapping")
    if [p["persona"] for p in puzzle["plays"]] != list(LIMITS):
        raise ValueError("Missing or reordered persona")
    for row in puzzle["plays"]:
        limit = LIMITS[row["persona"]]
        done = set()
        hits = streak = 0
        known = {}
        lookup = {w["id"]: w for w in words}
        for move in row["attempts"]:
            k = move["word"]
            if k in done or k not in expected or streak >= limit:
                raise ValueError("Invalid attempt sequence")
            done.add(k)
            points = coords(lookup[k])
            mask = "".join(known.get(cell, ".") for cell in points)
            guess = move["guess"]
            if guess and (
                not re.fullmatch("[A-Z]+", guess) or not re.fullmatch(mask, guess)
            ):
                raise ValueError("Illegal guess")
            if guess == expected[k]["answer"]:
                known.update(zip(points, guess))
                hits += 1
                streak = 0
            else:
                streak += 1
        if (
            hits != row["words_solved"]
            or (streak >= limit) != row["gave_up"]
            or len(done) < 8
            and streak < limit
        ):
            raise ValueError("Invalid scoring or stop")
