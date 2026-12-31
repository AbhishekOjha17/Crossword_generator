"""Bundle only editorial rewrites and simulated paths. Omit raw articles and gap clues."""

import json
from pathlib import Path


def render(path, data):
    result = []
    for d in data:
        table = []
        lookup = {}

        def compact(event):
            key = json.dumps(event, sort_keys=True)
            if key not in lookup:
                lookup[key] = len(table)
                table.append(event)
            return lookup[key]

        routes = {}
        for reader, styles in d["paths"].items():
            routes[reader] = {
                who: {
                    start: [
                        r["no_letters"],
                        r["gave_up"],
                        [compact(e) for e in r["trace"]],
                    ]
                    for start, r in starts.items()
                }
                for who, starts in styles["rewrite"].items()
            }
        entries = [{k: v for k, v in w.items() if k != "clue"} for w in d["entries"]]
        result.append(
            dict(action=d["action"], entries=entries, routes=routes, events=table)
        )
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    payload = json.dumps(result, separators=(",", ":")).replace("<", r"\u003c")
    path.write_text(
        template.replace("/*REPLAY*/", payload), encoding="utf8", newline="\n"
    )
