"""An opt-in, local, single-device reader study on locked development stories."""

import argparse
import json
import random
import re
import secrets
import statistics
import time
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .contrast import crossing_masks, panel
from .news import ROOT, STOP, words
from .player import guess, passages
from .readers import Reader, observe

STORE = ROOT / "participants" / "reader-v1"
ROLES = ("solve", "choose", "recall")
SECONDS = 45


def targets():
    days = []
    for day, stories, board in panel():
        docs = {s.url: s for s in stories}
        items = []
        for w, blank, one in crossing_masks(board["words"]):
            doc = docs[w["source"]["url"]]
            items.append((day, doc, w, blank, one))
        days.append(items)
    return days


def plan(days, rng):
    """One new story per day. Each person stays in one arm to limit priming."""
    role = rng.choice(ROLES)
    choices = [rng.choice(group) for group in days]
    rng.shuffle(choices)
    conditions = [
        ("rewrite", False),
        ("rewrite", True),
        ("clue", False),
        ("clue", True),
    ]
    conditions.append(rng.choice(conditions))
    rng.shuffle(conditions)
    return role, list(zip(choices, conditions))


def shortlist(view):
    """A simple no-label baseline for three visible single-word selections."""
    counts = Counter()
    for title, text in view:
        for w in re.findall(r"\b[A-Za-z]{3,9}\b", title + " " + text):
            if w.upper() not in STOP:
                counts[w.upper()] += 1
    return [w for w, _ in counts.most_common(3)]


def forecast(doc, clue, mask, role, dwell):
    single = ((doc.title, doc.body),)
    # A post-hoc diagnostic. This view knows what was on screen, unlike a blind prediction.
    exposed = "\n".join(p for p, ms in zip(paragraphs(doc), dwell) if ms >= 500)
    matched = ((doc.title, exposed),)
    if role == "solve":
        preds = {"original": guess(clue, mask, passages(single))}
        for view in ("full", "lead", "skim", "headlines"):
            preds[view] = Reader(observe(single, view))(clue, mask)
        preds["visible"] = Reader(observe(matched))(clue, mask)
        return preds
    return {"visible": shortlist(matched)} | {
        mode: shortlist(observe(single, mode))
        for mode in ("full", "lead", "skim", "headlines")
    }


def paragraphs(doc):
    return [p for p in doc.body.splitlines() if p.strip()]


class Session:
    def __init__(self, days, rng, folder, role=None):
        self.role, self.trials = plan(days, rng)
        if role is not None:
            self.role = role
        self.folder = folder
        self.rows = []
        self.phase = "read"
        self.start = time.monotonic()
        self.token = secrets.token_hex(16)

    def public(self):
        if self.phase == "done":
            return {"phase": "done"}
        (day, doc, w, blank, one), (style, letter) = self.trials[len(self.rows)]
        info = dict(
            phase=self.phase,
            index=len(self.rows) + 1,
            total=len(self.trials),
            role=self.role,
            token=self.token,
        )
        if self.phase == "read":
            return dict(
                **info,
                title=doc.title,
                paragraphs=paragraphs(doc),
                topic=doc.topic,
                day=day,
                seconds=SECONDS,
            )
        if self.role == "solve":
            return dict(**info, clue=w[style], mask=one if letter else blank)
        return info

    def advance(self, msg):
        if (
            self.phase == "done"
            or msg.get("token") != self.token
            or msg.get("phase") != self.phase
        ):
            raise ValueError("Stale trial")
        (day, doc, w, blank, one), (style, letter) = self.trials[len(self.rows)]
        if self.phase == "read":
            dwell = msg.get("dwell", [])
            # Dwell counters reflect visibility only, not eye movements.
            if (
                not isinstance(dwell, list)
                or len(dwell) != len(paragraphs(doc))
                or not all(type(t) is int and 0 <= t <= 46000 for t in dwell)
            ):
                raise ValueError("Bad exposure data")
            self.visible = dwell
            self.elapsed = min(SECONDS, round(time.monotonic() - self.start, 2))
            self.phase = "respond"
            self.token = secrets.token_hex(16)
            return self.public()
        value = msg.get("response", "")
        if not isinstance(value, str) or len(value) > 500:
            raise ValueError("Response too long")
        picks = list(dict.fromkeys(words(value)))
        answer = w["answer"]
        mask = one if letter else blank
        preds = forecast(doc, w[style], mask, self.role, self.visible)
        result = dict(
            day=day,
            entry=w["id"],
            topic=doc.topic,
            seconds=self.elapsed,
            visible_ms=self.visible,
            target_on_screen=answer in words(doc.title)
            or any(
                ms >= 500 and answer in words(line)
                for ms, line in zip(self.visible, paragraphs(doc))
            ),
            skipped=not bool(picks),
            order=len(self.rows) + 1,
        )
        if self.role == "solve":
            g = value.strip().upper()
            if g and not re.fullmatch("[A-Z]{3,9}", g):
                raise ValueError("Enter one alphabetic answer")
            if g and not re.fullmatch(mask, g):
                raise ValueError("Check the answer length and letters")
            result.update(
                style=style,
                letter=letter,
                correct=g == answer,
                readers={
                    n: dict(correct=v == answer, matched=bool(g) and v == g)
                    for n, v in preds.items()
                },
            )
        else:
            if (
                self.role == "choose"
                and value.strip()
                and (
                    len(value.split()) > 3
                    or any(not re.fullmatch("[a-zA-Z]{3,9}", t) for t in value.split())
                )
            ):
                raise ValueError("Enter up to three words, 3 to 9 letters each")
            result.update(
                mentioned=answer in picks,
                words_entered=len(picks),
                overlaps={k: len(set(v) & set(picks)) for k, v in preds.items()},
            )
        self.rows.append(result)
        if len(self.rows) == len(self.trials):
            self.phase = "done"
            self.folder.mkdir(exist_ok=True, parents=True)
            file = self.folder / (secrets.token_hex(12) + ".json")
            with file.open("x", encoding="utf8") as f:
                json.dump(
                    dict(protocol="reader-v1", role=self.role, rows=self.rows),
                    f,
                    indent=2,
                )
        else:
            self.phase = "read"
        self.token = secrets.token_hex(16)
        self.start = time.monotonic()
        return self.public()


def report(folder=STORE):
    data = [json.loads(f.read_text(encoding="utf8")) for f in folder.glob("*.json")]
    print(f"{len(data)} completed sessions. Practice folder excluded.")
    for role in ROLES:
        people = [s for s in data if s["role"] == role]
        if not people:
            continue
        rows = [r for s in people for r in s["rows"]]
        print(
            f"\n{role} | {len(people)} sessions, {len(rows)} trials, {sum(r['skipped'] for r in rows)} skips"
        )
        print(
            "Target in headline or an exposed paragraph",
            sum(r["target_on_screen"] for r in rows),
            "/",
            len(rows),
        )
        if role == "solve":
            for style in ("clue", "rewrite"):
                for bit in (False, True):
                    part = [
                        r for r in rows if r["style"] == style and r["letter"] == bit
                    ]
                    if not part:
                        continue
                    print(
                        style,
                        "one letter" if bit else "blank",
                        sum(r["correct"] for r in part),
                        "/",
                        len(part),
                    )
            for name in rows[0]["readers"]:
                same = sum(r["readers"][name]["correct"] == r["correct"] for r in rows)
                wrong = [r for r in rows if not r["correct"] and not r["skipped"]]
                hits = sum(r["readers"][name]["matched"] for r in wrong)
                print(
                    name,
                    f"same success/failure {same}/{len(rows)}, same wrong guess {hits}/{len(wrong)}",
                )
        else:
            print("Target mentioned", sum(r["mentioned"] for r in rows), "/", len(rows))
            for name in rows[0]["overlaps"]:
                print(
                    name,
                    "mean top-three overlap",
                    round(statistics.mean(r["overlaps"][name] for r in rows), 3),
                )


def serve(port=8765, demo=False, role=None, launch=False):
    home = Path(__file__).with_name("study.html").read_bytes()
    days = targets()
    dest = ROOT / "private" / "practice" if demo else STORE
    sessions = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, code, body, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != "/" or self.headers.get("Host") != address:
                return self.respond(404, b"{}")
            self.respond(
                200,
                home.replace(b"__PRACTICE__", b"true" if demo else b"false"),
                "text/html",
            )

        def do_POST(self):
            if (
                self.headers.get("Origin") != "http://" + address
                or self.headers.get("Host") != address
            ):
                return self.respond(403, b"{}")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 48000:
                    raise ValueError("Invalid input")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Invalid payload")
                for sid, s in list(sessions.items()):
                    if time.monotonic() - s.start > 1800:
                        sessions.pop(sid)
                if self.path == "/begin" and data.get("consent") is True:
                    sid = secrets.token_hex(16)
                    sessions[sid] = Session(days, random.SystemRandom(), dest, role)
                    result = dict(**sessions[sid].public(), sid=sid)
                elif self.path == "/discard":
                    sessions.pop(data.get("sid"), None)
                    result = {"phase": "discarded"}
                elif self.path == "/next" and data.get("sid") in sessions:
                    sid = data["sid"]
                    result = sessions[sid].advance(data)
                    if result["phase"] == "done":
                        del sessions[sid]
                else:
                    raise ValueError("Session expired. Reload to start again.")
                self.respond(200, json.dumps(result).encode())
            except (ValueError, TypeError, KeyError) as exc:
                self.respond(400, json.dumps(dict(error=str(exc)[:100])).encode())

    http = HTTPServer(("127.0.0.1", port), Handler)
    address = f"127.0.0.1:{http.server_port}"
    print(f"Open http://{address}/ on this computer. Ctrl+C to stop.", flush=True)
    if launch:
        webbrowser.open("http://" + address + "/")
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        http.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--practice", action="store_true", help="Keep demo responses out of the study"
    )
    parser.add_argument(
        "--role", choices=ROLES, help="Test a specific arm in practice mode"
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--open", action="store_true", help="Open the localhost page in your browser"
    )
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.role and not args.practice:
        parser.error("Only practice may force a role")
    if args.report:
        report()
    else:
        serve(args.port, args.practice, args.role, args.open)
