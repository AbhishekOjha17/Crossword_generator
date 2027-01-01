"""Deterministic offline substitute for testing the V2 workflow."""

import re
from string import ascii_uppercase

from daily.player import LIMITS


def _words(text):
    return re.findall(r"[A-Za-z]+", text)


def _clue(entry, answers):
    words = _words(entry["span"])
    positions = [i for i, word in enumerate(words) if word.upper() == entry["answer"]]
    for i in positions:
        for width in range(3, 8):
            for before in range(width + 1):
                context = (
                    words[max(0, i - before) : i]
                    + words[i + 1 : i + 1 + width - before]
                )
                candidate = " ".join(["Reported alongside", *context])
                if 3 <= len(candidate.split()) <= 10 and _no_answers(
                    candidate, answers
                ):
                    return candidate
    for candidate in (
        "Which name appeared in this report",
        "Identify the item in recent coverage",
        "Term taken from a dated passage",
    ):
        if _no_answers(candidate, answers):
            return candidate
    # The simulated fact reviewer does not treat these generated prompts as evidence.
    # Repeated letters provide a deterministic format-only fallback.
    for letter in ascii_uppercase:
        candidate = " ".join([letter] * 3)
        if _no_answers(candidate, answers):
            return candidate
    raise ValueError("no offline clue fits the selected board")


def _no_answers(clue, answers):
    joined = "".join(_words(clue)).upper()
    return all(answer not in joined for answer in answers)


def _plans(payload):
    entries = payload["entries"]
    plans = {}
    for persona in LIMITS:
        topic = persona.removesuffix("_fan")
        ranked = sorted(
            entries,
            key=lambda entry: (
                entry["topic"] != topic,
                entry.get("depth") != "headline",
            ),
        )
        order = [entry["id"] for entry in ranked]
        indices = {word: index for index, word in enumerate(order)}
        solves = [
            entry["id"]
            for entry in ranked
            if entry["topic"] == topic or entry.get("depth") == "headline"
        ]
        edges = []
        for left, right in payload["crossings"]:
            earlier, later = sorted((left, right), key=indices.__getitem__)
            if earlier in solves:
                edges.append([earlier, later])
        plans[persona] = dict(order=order, solves=solves, edges=edges)
    return plans


def _guess(payload):
    entries = payload["entries"]
    best = None
    for entry in entries:
        clue = set(word.upper() for word in _words(entry["clue"])) - {
            "REPORTED",
            "ALONGSIDE",
        }
        mask = re.compile(entry["mask"])
        visible_letters = sum(letter != "." for letter in entry["mask"])
        for source in payload["excerpts"]:
            tokens = list(re.finditer(r"[A-Za-z]+", source["text"]))
            for i, token in enumerate(tokens):
                guess = token.group().upper()
                if guess in clue or not mask.fullmatch(guess):
                    continue
                nearest = {}
                for j in range(max(i - 5, 0), min(i + 6, len(tokens))):
                    word = tokens[j].group().upper()
                    if word in clue:
                        nearest[word] = min(nearest.get(word, 6), abs(j - i))
                if not nearest:
                    continue
                score = (len(nearest), visible_letters, -sum(nearest.values()))
                if best is None or score > best[0]:
                    start, end = (
                        tokens[max(i - 5, 0)].start(),
                        tokens[min(i + 5, len(tokens) - 1)].end(),
                    )
                    quote = source["text"][start:end]
                    best = (
                        score,
                        entry["id"],
                        guess,
                        dict(id=source["id"], quote=quote),
                    )
    if best is None:
        return dict(
            word=entries[0]["id"],
            action="pass",
            guess="",
            support="unknown",
            citations=[],
            confidence="unknown",
        )
    score, word, guess, citation = best
    return dict(
        word=word,
        action="guess",
        guess=guess,
        support="mixed" if score[1] else "excerpt",
        citations=[citation],
        confidence="medium" if score[0] >= 2 else "low",
    )


class Simulator:
    """A stateless simulation of the JSON roles using only the current payload."""

    simulated = True

    def __call__(self, role, system, payload):
        if role == "creator":
            board = payload["boards"][0]
            answers = {entry["answer"] for entry in board["entries"]}
            return dict(
                board=board["id"],
                reason="Deterministic offline layout selection.",
                clues={
                    entry["id"]: _clue(entry, answers) for entry in board["entries"]
                },
            )
        if role == "blind":
            return dict(rivals={word: "" for word in payload["clues"]})
        if role == "fact":
            return dict(rejected={})
        if role == "plan":
            return dict(plans=_plans(payload))
        if role == "player":
            return _guess(payload)
        if role == "review":
            headlines = payload["controls"]["headlines"]
            if min(payload["scores"]) < 5 and headlines < 6:
                return dict(
                    control="headlines",
                    value=headlines + 1,
                    reason="A simulator score fell below the target.",
                    alternative="Affected guesses may need an earlier crossing.",
                    prediction="A headline increases accessible clues on the next board.",
                    risk="Another persona may solve more than six entries.",
                    evidence="sports_fan:1",
                )
            return dict(
                control="hold",
                value=None,
                reason="No additional headline needed or available.",
                evidence="sports_fan:1",
                risk="Another date may differ.",
                alternative="Change the balance.",
                prediction="Keep the same headline target.",
            )
        if role == "writer":
            answers = {e["answer"] for e in payload["entries"]}
            return dict(clues={e["id"]: _clue(e, answers) for e in payload["entries"]})
        raise ValueError(f"unknown simulation role: {role}")
