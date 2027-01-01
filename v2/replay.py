"""Counterfactual probe of one recorded decision, isolated from learning and scores."""

from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path

from daily.news import ROOT, digest
from daily.player import LIMITS, coords

from .play import SYSTEM, _move
from .provider import Groq, read, save, tokenizer
from .simulator import Simulator


def probe(puzzle, persona, pack, trace, turn, condition, ask):
    if condition not in ("no-news", "no-letters"):
        raise ValueError("Unknown comparison")
    if not 1 <= turn <= len(trace):
        raise ValueError("Target must be a recorded turn")
    words = {w["id"]: w for w in puzzle["words"]}
    current = trace[turn - 1]
    target = words[current["word"]]
    cells = coords(target)
    earned = {}
    for row in trace[: turn - 1]:
        if row["correct"]:
            earned.update(zip(coords(words[row["word"]]), row["guess"]))
    mask = "".join(earned.get(cell, ".") for cell in cells)
    if mask != current["mask"]:
        raise ValueError("Recorded letters do not follow from earlier successes")
    if condition == "no-letters" and not earned.keys() & set(cells):
        raise ValueError("No earned crossing to remove")
    predictions = {}
    for variant in ("matched", condition):
        visible = earned.copy()
        if variant == "no-letters":
            for cell in cells:
                visible.pop(cell, None)
        grid = [
            "".join(
                "#" if ch == "#" else visible.get((r, c), ".")
                for c, ch in enumerate(row, 1)
            )
            for r, row in enumerate(puzzle["grid"], 1)
        ]
        shown = "".join(visible.get(cell, ".") for cell in cells)
        excerpts = [] if variant == "no-news" else pack["excerpts"]
        item = {k: target[k] for k in ("id", "row", "col", "direction", "clue")}
        item.update(mask=shown, length=len(shown))
        # Same forced target in both branches. Omit earlier answer strings which
        # would trivially reconstruct the hidden letter from the crossing.
        payload = dict(
            persona=persona,
            board=grid,
            entries=[item],
            excerpts=excerpts,
            history=[],
            streak=trace[turn - 2]["streak"] if turn > 1 else 0,
            miss_limit=LIMITS[persona],
        )
        prompt = (
            SYSTEM
            + "\nEvaluate this single forced target using only the visible evidence."
        )
        for attempt in range(2):
            reply = ask("player", prompt, deepcopy(payload))
            try:
                move = _move(
                    reply,
                    [target["id"]],
                    {target["id"]: shown},
                    {x["id"]: x["text"] for x in excerpts},
                )
                break
            except ValueError as exc:
                if attempt:
                    raise
                prompt += "\nFormat correction: " + str(exc)
        predictions[variant] = dict(
            mask=shown,
            guess=move["guess"],
            correct=move["guess"] == target["answer"],
            support=move["support"],
        )
    return dict(
        persona=persona,
        word=target["id"],
        turn=turn,
        condition=condition,
        official_correct=current["correct"],
        branches=predictions,
        delta=int(predictions["matched"]["correct"])
        - int(predictions[condition]["correct"]),
        interpretation="Forced target. No prior guess strings or reordering. Not an official score.",
    )


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("round", type=Path)
    cli.add_argument("persona", choices=LIMITS)
    cli.add_argument("turn", type=int)
    cli.add_argument("condition", choices=["no-news", "no-letters"])
    cli.add_argument("--groq-free", action="store_true")
    a = cli.parse_args()
    folder = a.round
    if not folder.resolve().is_relative_to((ROOT / "private" / "v2").resolve()):
        cli.error("Use a saved V2 round directory under private/v2")
    if "test-" in folder.name or any(p.startswith("test-") for p in folder.parts):
        cli.error("Probe development games only")
    row = read(folder / "round.json")
    pack = read(folder / "memory.json")[a.persona]
    trace = row["traces"][a.persona]
    out = folder / "probes" / ("groq" if a.groq_free else "smoke")
    ask = Groq(ROOT, out / "cache", tokenizer(ROOT), 4) if a.groq_free else Simulator()
    ask.scope = digest([row["preplay"], a.persona, a.turn])
    result = probe(
        read(folder / "puzzle.json"), a.persona, pack, trace, a.turn, a.condition, ask
    )
    result["simulated"] = ask.simulated
    save(out / f"{a.persona}-{a.turn}-{a.condition}.json", result)
    print(result)


if __name__ == "__main__":
    main()
