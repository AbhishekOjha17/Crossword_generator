"""Offline exact-answer mention diagnostic on historical training boards."""

import argparse
import re
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

from daily.news import ROOT
from daily.player import LIMITS
from daily.recent import TRAIN, read_day
from v2.memory import blocks, build_pack
from v2.provider import read, save, tokenizer

CONDITIONS = [
    ("weighted_06", "weighted", 0.06),
    ("weighted_12", "weighted", 0.12),
    ("weighted_24", "weighted", 0.24),
    ("lead_12", "lead", 0.12),
    ("uniform_12", "uniform", 0.12),
    ("full", "full", 1),
    ("none", "none", 0),
]
SEEDS = tuple(range(8))


def payloads(directory):
    boards = [read(file) for file in sorted(directory.glob("round-*.json"))]
    if sorted(board["news_date"] for board in boards) != TRAIN:
        raise ValueError(
            "Expected one training board for each of the five registered V1 dates"
        )
    if any(len(board["words"]) != 8 for board in boards):
        raise ValueError("Expected eight entries on every board")
    return sorted(boards, key=lambda board: board["news_date"])


def measure(boards, load_day, counter, seeds=SEEDS):
    rows = []
    seen = set()
    for board in boards:
        day = board["news_date"]
        source = blocks(load_day(day, seen))
        count = lru_cache(maxsize=512)(counter)
        patterns = [
            re.compile(rf"\b{re.escape(entry['answer'])}\b", re.IGNORECASE)
            for entry in board["words"]
        ]
        mentions = {
            row["id"]: {
                i for i, pattern in enumerate(patterns) if pattern.search(row["text"])
            }
            for row in source
        }
        for persona in LIMITS:
            topic = persona.removesuffix("_fan")
            eligible = {
                b["id"]: b["kind"] == "headline"
                for b in source
                if b["kind"] == "headline" or b["topic"] == topic
            }
            available = set().union(*(mentions[key] for key in eligible))
            eligible_headlines = sum(eligible.values())
            for seed in seeds:
                for name, mode, fraction in CONDITIONS:
                    pack = build_pack(
                        source,
                        persona,
                        seed,
                        mode=mode,
                        fraction=fraction,
                        counter=count,
                    )
                    retained = [excerpt["id"] for excerpt in pack["excerpts"]]
                    retained_headlines = sum(eligible[key] for key in retained)
                    present = set().union(*(mentions[key] for key in retained))
                    rows.append(
                        dict(
                            day=day,
                            persona=persona,
                            seed=seed,
                            condition=name,
                            answers=len(patterns),
                            eligible_answers=len(available),
                            mentioned_answers=len(present),
                            eligible_tokens=pack["eligible_tokens"],
                            retained_tokens=pack["tokens"],
                            cap=pack["cap"],
                            eligible_headlines=eligible_headlines,
                            retained_headlines=retained_headlines,
                            eligible_body_blocks=len(eligible) - eligible_headlines,
                            retained_body_blocks=len(retained) - retained_headlines,
                        )
                    )
    return rows


def summarize(rows):
    aggregates = {}
    fields = (
        "answers",
        "eligible_answers",
        "mentioned_answers",
        "eligible_tokens",
        "retained_tokens",
        "eligible_headlines",
        "retained_headlines",
        "eligible_body_blocks",
        "retained_body_blocks",
    )
    for condition, _, _ in CONDITIONS:
        matched = [row for row in rows if row["condition"] == condition]
        counts = {key: sum(row[key] for row in matched) for key in fields}
        packs = len(matched)
        aggregates[condition] = dict(
            counts,
            packs=packs,
            mean_tokens=counts["retained_tokens"] / packs,
            mean_eligible_tokens=counts["eligible_tokens"] / packs,
            mention_rate=_ratio(counts, "mentioned_answers", "answers"),
            eligible_mention_rate=_ratio(
                counts, "mentioned_answers", "eligible_answers"
            ),
            token_retention_rate=_ratio(counts, "retained_tokens", "eligible_tokens"),
            headline_retention_rate=_ratio(
                counts, "retained_headlines", "eligible_headlines"
            ),
            body_retention_rate=_ratio(
                counts, "retained_body_blocks", "eligible_body_blocks"
            ),
        )
    return aggregates


def _ratio(counts, numerator, denominator):
    return counts[numerator] / counts[denominator] if counts[denominator] else None


def _percent(value):
    return f"{value:.1%}" if value is not None else "—"


def markdown(report):
    rows = [
        "# Historical attention diagnostic",
        "",
        "Five V1 training boards, three persona permissions and eight matched seeds per date and persona. "
        "The same seeded source-block draws are used across conditions. Exact, case-insensitive "
        "whole-word answer mentions are counted once per entry and pack. Eligibility means the "
        "answer appeared somewhere in the full permitted snapshot for that persona.",
        "",
        "| Condition | Answer mentions / all | Mentions / eligible | Mean retained / eligible tokens | Headline blocks retained | Body blocks retained |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for condition, stats in report["conditions"].items():
        present = stats["mentioned_answers"]
        rows.append(
            f"| {condition.replace('_', ' ')} | {present}/{stats['answers']} ({_percent(stats['mention_rate'])}) "
            f"| {present}/{stats['eligible_answers']} ({_percent(stats['eligible_mention_rate'])}) "
            f"| {stats['mean_tokens']:,.1f} / {stats['mean_eligible_tokens']:,.1f} "
            f"| {stats['retained_headlines']}/{stats['eligible_headlines']} ({_percent(stats['headline_retention_rate'])}) "
            f"| {stats['retained_body_blocks']}/{stats['eligible_body_blocks']} ({_percent(stats['body_retention_rate'])}) |"
        )
    rows.extend(
        [
            "",
            "Flat historical snapshots lack image, emphasis and layout cues. The retained fractions reflect "
            "the exact token budget, selection and intact-block packing. No players participated. These "
            "counts measure text availability. Recall and solve behavior require player evidence.",
            "",
            "The repeated seeds share dates, text and boards. Counts are descriptive and serve as a "
            "diagnostic independent of V2 learning and evaluation.",
            "",
        ]
    )
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "boards",
        type=Path,
        help="Directory containing the original V1 round JSON files",
    )
    args = parser.parse_args()
    boards = payloads(args.boards)
    with patch(
        "tiktoken.load.read_file",
        side_effect=RuntimeError("Exact tokenizer cache unavailable"),
    ):
        count = tokenizer(ROOT)
    rows = measure(boards, read_day, count)
    report = dict(
        diagnostic="historical V1 exact answer mentions",
        token_encoding="o200k_harmony",
        dates=[board["news_date"] for board in boards],
        seeds=list(SEEDS),
        conditions=summarize(rows),
        by_persona={
            persona: summarize([row for row in rows if row["persona"] == persona])
            for persona in LIMITS
        },
        rows=rows,
    )
    output = ROOT / "private" / "v2" / "attention"
    save(output / "summary.json", report)
    (output / "summary.md").write_text(markdown(report), encoding="utf8")
    print(output)


if __name__ == "__main__":
    main()
