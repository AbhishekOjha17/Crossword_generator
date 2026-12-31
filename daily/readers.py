"""Independent reader for natural clues. Never import creator data in this module."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log, sqrt

from .news import permitted
from .player import guess, passages

IGNORE = set(
    """an and are as at by for from had has have he her him his in into it its
of on or she the them they this to was were who whose with word first last second
after before half part name surname behind called over says title one""".split()
)


def terms(s):
    return re.findall("[A-Za-z]+|[0-9]+", s)


def stem(w):
    w = w.lower()
    if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def observe(view, mode="full", budget=100):
    """Choose what to remember before a clue arrives. Retain all permitted headlines."""
    if mode not in {"full", "lead", "skim", "headlines"}:
        raise ValueError(mode)
    result = []
    for title, body in view:
        blocks = [p for p in re.split(r"(?<=[.?!])\s+|\n+", body) if p.strip()]
        if mode == "headlines":
            blocks = []
        if mode == "skim":

            def order(pair):
                i, line = pair
                ws = line.split()
                emphasis = sum(t.istitle() or t.isdigit() for t in ws)
                return (i != 0, -emphasis / sqrt(len(ws) + 8), i)

            blocks = [s for _, s in sorted(enumerate(blocks), key=order)]
        pieces = []
        remaining = budget
        for s in blocks:
            if mode == "full":
                pieces.append(s)
            elif remaining > 0:
                ws = s.split()[:remaining]
                pieces.append(" ".join(ws))
                remaining -= len(ws)
        result.append((title, "\n".join(pieces)))
    return tuple(result)


@dataclass(frozen=True)
class Evidence:
    text: str
    terms: frozenset
    candidates: tuple
    headline: bool


class Reader:
    """Rank visible words by local evidence, not a guessed source-to-clue link."""

    def __init__(self, view, semantic=None):
        self.evidence = []
        self.counts = Counter()
        self.document_frequency = Counter()
        for title, body in view:
            for i, text in enumerate([title] + body.splitlines()):
                tok = terms(text)
                content = frozenset(stem(w) for w in tok if w.lower() not in IGNORE)
                if not content:
                    continue
                candidates = []
                for j, w in enumerate(tok):
                    if not re.fullmatch("[A-Za-z]{3,9}", w) or w.lower() in IGNORE:
                        continue
                    adjacent = frozenset(
                        stem(tok[k])
                        for k in (j - 1, j + 1)
                        if 0 <= k < len(tok) and tok[k].lower() not in IGNORE
                    )
                    candidates.append((w.upper(), w.istitle() or w.isupper(), adjacent))
                    self.counts[w.upper()] += 1
                self.document_frequency.update(content)
                self.evidence.append(Evidence(text, content, tuple(candidates), i == 0))
        self.idf = {
            t: log(1 + len(self.evidence) / (n + 0.5))
            for t, n in self.document_frequency.items()
        }
        self.semantic = semantic
        self.cache = {}

    def rank(self, clue, length):
        key = clue, length
        if key in self.cache:
            return self.cache[key]
        content = {stem(w) for w in terms(clue) if w.lower() not in IGNORE}
        literal = {t.upper() for t in terms(clue)}
        totals = defaultdict(float)
        for e in self.evidence:
            overlap = content & e.terms
            if not overlap:
                continue
            # Avoid giving a long paragraph credit simply for containing more words.
            lexical = sum(self.idf[t] for t in overlap) / sqrt(len(e.terms) + 5)
            score = lexical
            if self.semantic is not None:
                score = lexical * (1 + self.semantic(clue, e.text))
            for w, is_name, near in e.candidates:
                if w in literal or len(w) != length:
                    continue
                boost = (
                    1
                    + 0.30 * is_name
                    + 0.15 * e.headline
                    + 0.07 * min(4, self.counts[w])
                    + 0.45 * len(near & overlap)
                )
                totals[w] = max(totals[w], score * boost)
        ranking = sorted(totals, key=lambda w: (-totals[w], w))
        self.cache[key] = ranking
        return ranking

    def __call__(self, clue, mask):
        return next(
            (w for w in self.rank(clue, len(mask)) if re.fullmatch(mask, w)), ""
        )


def build_reader(stories, who, name, vectors=None):
    # Filter first, then build the independent index from plain text only.
    view = permitted(stories, who)
    if name == "original":
        idx = passages(view)
        return lambda clue, mask: guess(clue, mask, idx)
    if name == "semantic":
        if vectors is None:
            raise ValueError("Need local vectors")
        return Reader(observe(view), vectors)
    return Reader(observe(view, name))
