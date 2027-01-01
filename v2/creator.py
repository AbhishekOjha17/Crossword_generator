"""Bounded choices for a creative model. All answer evidence predates any turn."""

import re
from collections import Counter

from daily.grid import layouts, publish
from daily.news import TOPICS, extract
from daily.player import LIMITS, coords

START = dict(headlines=4, direct=3, focus="balanced", links=2, strategy="balanced")
RULE = (
    "Use only supplied references for facts and names. Ordinary word meanings, "
    "spelling and wordplay are allowed. Never invent claims. "
)
OPTIONS = dict(
    headlines=list(range(2, 7)),
    direct=list(range(1, 5)),
    focus=["balanced", *TOPICS],
    links=list(range(4)),
    strategy=["balanced", "topic-first", "bridge"],
)


def checked(ask, role, prompt, payload, validate):
    for attempt in range(2):
        response = ask(role, RULE + prompt, payload)
        try:
            return validate(response)
        except (TypeError, KeyError, ValueError, AttributeError, IndexError) as exc:
            if attempt:
                raise ValueError(
                    f"{role} response rejected after correction: {exc}"
                ) from exc
            prompt += f"\nCorrect this format or constraint problem: {str(exc)[:120]}. Return complete JSON."


def graph(words):
    return [
        [a["id"], b["id"]]
        for i, a in enumerate(words)
        for b in words[i + 1 :]
        if set(coords(a)) & set(coords(b))
    ]


def shortlist(day, stories, controls):
    entries = extract(stories)
    boards = layouts(entries, day)

    def cost(slots):
        heads = sum(s.e.depth == "headline" for s in slots)
        details = Counter(s.e.story.topic for s in slots if s.e.depth != "headline")
        focus = controls["focus"]
        focus_loss = (
            max(details.values(), default=0) - min(details[t] for t in TOPICS)
            if focus == "balanced"
            else -details[focus]
        )
        links = [
            (s, t)
            for i, s in enumerate(slots)
            for t in slots[i + 1 :]
            if set(s.points()) & set(t.points())
        ]
        bridges = sum(s.e.story.topic != t.e.story.topic for s, t in links)
        options = sum(s.e.depth != t.e.depth for s, t in links)
        strategy = controls["strategy"]
        priority = {"balanced": 0, "bridge": -bridges, "topic-first": -len(details)}[
            strategy
        ]
        return (
            abs(heads - controls["headlines"]),
            focus_loss,
            priority,
            abs(controls["links"] - options),
        )

    ranked = sorted(boards, key=cost)
    pool, unique = [], set()
    for slots in ranked:
        signature = tuple(sorted(s.e.answer for s in slots))
        if signature in unique:
            continue
        unique.add(signature)
        puzzle, audit = publish(slots, day, "v2-" + day)
        words = puzzle["words"]
        data = [
            dict(
                id=w["id"],
                answer=w["answer"],
                topic=w["topic"],
                depth=audit[w["id"]]["depth"],
                span=audit[w["id"]]["span"],
            )
            for w in words
        ]
        pool.append((puzzle, dict(id=len(pool), entries=data, crossings=graph(words))))
        if len(pool) == 3:
            break
    return pool


def text(x):
    if not isinstance(x, str) or not x.strip() or len(x) > 900:
        raise ValueError("Expected a short nonempty string")
    return x.strip()


def check_clues(clues, entries):
    if set(clues) != {w["id"] for w in entries}:
        raise ValueError("Return a clue for every selected entry ID")
    for k, c in clues.items():
        plain = re.sub("[^A-Z]", "", text(c).upper())
        if (
            not 3 <= len(c.split()) <= 10
            or "_" in c
            or "[TARGET]" in c.upper()
            or not plain
        ):
            raise ValueError(f"{k} must be 3–10 words, no blanks")
        if any(w["answer"] in plain for w in entries):
            raise ValueError(f"{k} gives away a board answer")


def grounding(clues, entries):
    """A necessary lexical guard. Semantic review is still required."""
    errors = {}
    stop = {
        "the",
        "one",
        "for",
        "with",
        "from",
        "his",
        "her",
        "and",
        "this",
        "that",
        "its",
        "what",
        "who",
        "which",
        "you",
        "our",
        "was",
        "how",
        "when",
        "are",
        "all",
        "had",
    }

    def nums(s):
        return set(re.findall(r"\b\d+(?:[.,]\d+)*\b", s))

    def words(s):
        return set(re.findall("[a-z]{3,}", s.lower())) - stop

    for entry in entries:
        k, span = entry["id"], entry["span"]
        clue = clues[k]
        if nums(clue) - nums(span):
            errors[k] = "Remove unsupported numbers. Use only numbers from the span."
        elif words(clue).difference(words(span)) & {
            "site",
            "venue",
            "headquarters",
            "birthplace",
            "hometown",
            "capital",
            "founder",
            "chief",
            "ceo",
            "commissioner",
            "president",
            "captain",
            "actor",
            "director",
            "leader",
            "champion",
            "winner",
            "coach",
            "british",
            "english",
            "american",
            "australian",
            "indian",
            "french",
            "spanish",
            "german",
        }:
            errors[k] = (
                "Remove the unsupported place, occupation, nationality or title. Stick to the supplied text."
            )
        elif not words(clue) & words(span):
            errors[k] = (
                "Include a distinctive word verbatim from this span, excluding the answer."
            )
    return errors


def review_rows(entries, clues, rivals):
    """Resolve spelling and references before sending a semantic review request."""
    rows = {}
    for entry in entries:
        key, span = entry["id"], entry["span"]
        match = re.search(r"\b" + re.escape(entry["answer"]) + r"\b", span, re.I)
        if not match:
            raise ValueError(f"Missing exact source token for {key}")
        rows[key] = {
            "clue": clues[key],
            "answer_in_source": match.group(),
            "reference": span,
            "other_guess": rivals[key] or None,
        }
    return rows


def create(day, stories, controls, ask):
    pool = shortlist(day, stories, controls)
    proposals = [p[1] for p in pool]

    def choice(reply):
        n = reply["board"]
        if type(n) is not int or not 0 <= n < len(pool):
            raise ValueError("Select a listed integer board id")
        return n, text(reply["reason"])

    n, reason = checked(
        ask,
        "creator",
        "Choose one board for 5-6 solves each by sports, entertainment and current affairs fans. "
        "Fans may see headlines plus details within their topic, then forget passages. "
        "Apply the strategy. Explain your choice vs a specific alternative layout in one sentence. "
        'Return only {"board":0,"reason":"..."}.',
        dict(boards=proposals, controls=controls),
        choice,
    )
    puzzle, proposal = pool[n]
    entries = proposal["entries"]
    # The selected source order assigns a reproducible writing brief, not a claim
    # that humans will find the clue easy.
    direct_ids = {
        w["id"]
        for w in sorted(entries, key=lambda x: x["depth"] != "headline")[
            : controls["direct"]
        ]
    }
    for item in entries:
        item["style"] = "direct" if item["id"] in direct_ids else "indirect"

    def writing(r):
        check_clues(r["clues"], entries)
        return r["clues"]

    # Mask the answer to prevent source copying. The fact reviewer retains the original.
    redacted = [
        dict(
            id=w["id"],
            length=len(w["answer"]),
            topic=w["topic"],
            style=w["style"],
            span=re.sub(
                r"\b" + w["answer"] + r"\b", "[TARGET]", w["span"], flags=re.IGNORECASE
            ),
        )
        for w in entries
    ]
    clues = checked(
        ask,
        "writer",
        "The answer is [TARGET] in its own span. Point to it without writing it or the placeholder. "
        "Write a precise question or definition whose answer is the missing token. "
        "For 'Robert [TARGET] cast as Bond' ask 'Robert cast as Bond, by surname'. "
        "For 'KP [TARGET] represents the players' ask 'Second half of the players’ representative KP'. "
        "For 'Silver [TARGET] Playbook' ask 'Middle word in Silver Playbook title'. "
        "Preserve the name fragments directly beside the hidden word. Avoid a summary of the story. "
        "Write one short, fun crossword clue per supplied ID. Each clue has 3 to 10 words. "
        "No underscores, no blanks, and NEVER write any of the answers in any clue. "
        "Use the exact same IDs. Copy a distinctive word of 3+ letters from each matching span. "
        "Do not assume occupations, nationalities, relationships or dates absent from the span. "
        "Follow each style tag. Direct clues use definitions and indirect clues use playful associations. "
        'Return {"clues":{"ID":"short hint", ...}} covering all eight entries.',
        dict(entries=entries if ask.simulated else redacted, direct=controls["direct"]),
        writing,
    )
    ids = set(clues)

    def validate_blind(r):
        rivals = r["rivals"]
        if set(rivals) != ids:
            raise ValueError("Return every clue id")
        for k, v in rivals.items():
            if not isinstance(v, str) or (
                v and (not re.fullmatch("[A-Za-z]+", v) or len(v) != lengths[k])
            ):
                raise ValueError(
                    f"Give one exact length answer or empty string for {k}"
                )
        return {k: v.upper() for k, v in rivals.items()}

    lengths = {w["id"]: len(w["answer"]) for w in entries}

    def validate_fact(r):
        rejected = r["rejected"]
        if not isinstance(rejected, dict) or not set(rejected) <= ids:
            raise ValueError("Use an object keyed by rejected IDs")
        for reason in rejected.values():
            text(reason)
        return rejected

    audits = []
    for attempt in range(2):
        rivals = checked(
            ask,
            "blind",
            'Solve blind. Give a plausible answer per clue or "" if none fits exactly. '
            'Return {"rivals":{"1A":"...",...}}. Only A-Z letters or empty strings.',
            dict(clues=clues, lengths=lengths),
            validate_blind,
        )
        rejected = checked(
            ask,
            "fact",
            "Independently assess each crossword clue. answer_in_source is an exact, "
            "case-preserving match already verified against reference. Check whether "
            "the clue fairly points to that answer given the reference. Reject unsupported "
            "claims, misleading wording, and genuinely equally valid alternatives. "
            "A null other_guess indicates a pass. This alone says nothing about fairness. "
            "For a rejection cite the specific problem and a useful anchor from that reference. "
            'Return a rejected object mapping entry IDs to reasons. If all pass use {"rejected":{}}.',
            dict(items=review_rows(entries, clues, rivals)),
            validate_fact,
        )
        if not ask.simulated:
            rejected.update(grounding(clues, entries))
        audits.append(dict(blind=rivals, rejected=rejected.copy(), clues=clues.copy()))
        if not rejected:
            break
        if attempt:
            raise ValueError(
                "Failed factual review after one rewrite: " + str(sorted(rejected))
            )

        def fix(r):
            if set(r["clues"]) != set(rejected):
                raise ValueError("Only rewrite rejected IDs")
            new = {**clues, **r["clues"]}
            check_clues(new, entries)
            return new

        clues = checked(
            ask,
            "rewrite",
            "Write a direct crossword clue for each missing word. The left and right "
            "fields contain the text immediately before and after that word. "
            "Ask for its position in a name or phrase. Example: left 'AB', right "
            "'represented the club' becomes 'Word after AB in the club representative’s name'. "
            "For a place name, ask which word precedes or follows a known part. "
            "Copy a distinctive word from left or right. Use only these facts. "
            "No answers, blanks, or placeholders. 3–10 words each. "
            "Return a clues object with exactly the listed IDs.",
            dict(
                items={
                    w["id"]: dict(
                        left=w["span"].partition("[TARGET]")[0],
                        right=w["span"].partition("[TARGET]")[2],
                        length=w["length"],
                        issue=rejected[w["id"]],
                    )
                    for w in redacted
                    if w["id"] in rejected
                }
            ),
            fix,
        )
    for w in puzzle["words"]:
        w["clue"] = clues[w["id"]]
    for w in entries:
        w["clue"] = clues[w["id"]]
        w["blind"] = rivals[w["id"]]
    return (
        puzzle,
        entries,
        dict(
            selected=n,
            reason=reason,
            alternatives=[[w["answer"] for w in p["entries"]] for p in proposals],
            reviews=audits,
        ),
    )


def predict(entries, controls, crossings, ask):
    keys = {w["id"] for w in entries}

    def validate(r):
        plans = r["plans"]
        if set(plans) != set(LIMITS):
            raise ValueError("Supply all three fan keys")
        result = {}
        for fan, x in plans.items():
            order, solves = x["order"], x["solves"]
            if not isinstance(order, list) or len(order) != 8 or set(order) != keys:
                raise ValueError("Order must be a permutation of the eight entry IDs")
            if (
                not isinstance(solves, list)
                or not set(solves) <= keys
                or len(solves) != len(set(solves))
            ):
                raise ValueError("Invalid predicted solves")
            edges = x["edges"]
            if not isinstance(edges, list):
                raise ValueError("Expected edge list")
            seen = set()
            feasible, unsupported = [], []
            for a, b in edges:
                if (
                    ([a, b] not in crossings and [b, a] not in crossings)
                    or order.index(a) >= order.index(b)
                    or (a, b) in seen
                ):
                    raise ValueError(
                        f"Invalid edge {a} to {b} for {fan}. Use fewer edges or []"
                    )
                seen.add((a, b))
                # A geometric crossing only exposes a letter if its donor is solved.
                (feasible if a in solves else unsupported).append([a, b])
            result[fan] = dict(order=order, solves=solves, edges=feasible)
            if unsupported:
                result[fan]["unsolved_donor_edges"] = unsupported
        return result

    return checked(
        ask,
        "plan",
        "Predict attempts independently for all fans before play. They may remember headlines and only "
        "their own topic details. Order MUST contain all eight IDs, even misses. Give solved IDs and a few high-value crossing dependencies. "
        "An edge [donor,target] must be a listed crossing in either direction, donor solved earlier. "
        'Output {"plans":{"sports_fan":{"order":[all 8 IDs],"solves":[IDs],"edges":[["1A","1D"]]},'
        '"entertainment_fan":{...},"current_affairs_fan":{...}}}. Use [] for uncertain edges.',
        dict(entries=entries, controls=controls, crossings=crossings),
        validate,
    )
