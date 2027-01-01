"""Play one complete day and allow a single change to the creator for tomorrow."""

from dataclasses import asdict

from daily.news import digest
from daily.player import LIMITS

from .audit import describe, exposure, verify
from .creator import create, graph, predict
from .memory import blocks, build_pack
from .play import compare_route, play
from .policy import review
from .provider import save


def game(
    snapshot,
    policy,
    ask,
    folder,
    counter,
    *,
    learn=True,
    mode="weighted",
    fraction=0.12,
):
    day, stories, html = snapshot
    source = blocks(stories, html)
    for s in source:
        s["id"] = s["id"][:10]
    if len({s["id"] for s in source}) != len(source):
        raise ValueError("Duplicate memory ID")
    packs = {
        p: build_pack(
            source, p, day + "|" + p, mode=mode, fraction=fraction, counter=counter
        )
        for p in LIMITS
    }
    save(folder / "memory.json", packs)
    puzzle, entries, choice = create(day, stories, policy, ask)
    cross = graph(puzzle["words"])
    plans = predict(entries, policy, cross, ask)
    seal = dict(
        day=day,
        before=policy,
        entries=entries,
        plans=plans,
        choice=choice,
        grid=puzzle["grid"],
        layout=describe(puzzle, entries, policy, plans),
        memory_tags=exposure(entries, packs, source, puzzle),
        snapshot=digest([asdict(s) for s in stories]),
        blocks=digest(source),
        memory={
            p: {
                k: x[k]
                for k in ("mode", "tokens", "eligible_tokens", "cap", "fingerprint")
            }
            for p, x in packs.items()
        },
    )
    save(folder / "preplay.json", seal)
    traces, routes = {}, {}
    for p in LIMITS:
        result, trace = play(puzzle, p, packs[p], ask)
        puzzle["plays"].append(result)
        traces[p] = trace
        routes[p] = compare_route(plans[p], trace)
        save(folder / (p + ".json"), trace)
    verify(puzzle, entries, stories)
    scores = [x["words_solved"] for x in puzzle["plays"]]
    record = dict(
        **seal,
        traces=traces,
        routes=routes,
        scores=scores,
        gap=sum(max(0, 5 - x, x - 6) for x in scores),
        preplay=digest(seal),
    )
    if learn:
        after, decision = review(record, ask)
    else:
        after, decision = (
            policy,
            dict(control="hold", reason="Frozen evaluation", prediction=""),
        )
    record.update(after=after, review=decision)
    save(folder / "puzzle.json", puzzle)
    save(folder / "round.json", record)
    return record
