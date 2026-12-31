"""Write a self-contained, local-only clue comparison. No article bodies are included."""

import json
from pathlib import Path


def render_lab(folder, boards, tests, summary):
    questions = []
    for day, stories, b in boards:
        for w in b["words"]:
            questions.append(
                dict(
                    day=day,
                    id=w["id"],
                    answer=w["answer"],
                    gap=w["clue"],
                    rewrite=w["rewrite"],
                    url=w["source"]["url"],
                )
            )
    records = json.dumps([questions, tests, summary], separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    (folder / "index.html").write_text(
        template.replace("/*DATA*/", records), encoding="utf8"
    )
