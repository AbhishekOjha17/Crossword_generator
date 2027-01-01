"""Audit the completed fast study and its exports using only local files."""

import json
import re

from daily.news import ROOT
from daily.player import LIMITS


DATES = [f"2026-12-{day}" for day in range(25, 32)] + ["2027-01-01"]
LEARNING_GAMES = 5


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def positions(entry):
    row, col = entry["row"], entry["col"]
    if entry["direction"] == "across":
        return [(row, col + i) for i in range(len(entry["answer"]))]
    require(entry["direction"] == "down", f"Invalid direction for {entry['id']}")
    return [(row + i, col) for i in range(len(entry["answer"]))]


def verify_play(entries, trace, result, persona, day):
    pending = {word: positions(entry) for word, entry in entries.items()}
    confirmed = {}
    attempts = []
    streak = solved = 0
    limit = LIMITS[persona]
    require(isinstance(trace, list) and trace, f"{day} {persona}: missing trace")
    for number, turn in enumerate(trace, 1):
        label = f"{day} {persona} turn {number}"
        word = turn["word"]
        require(streak < limit, f"{label}: turn after consecutive-miss limit")
        require(word in pending, f"{label}: repeated or unknown entry {word}")
        pick = max(pending, key=lambda entry: len(confirmed.keys() & set(pending[entry])))
        require(word == pick, f"{label}: expected entry {pick}, found {word}")
        cells = pending.pop(word)
        mask = "".join(confirmed.get(cell, ".") for cell in cells)
        require(turn["mask"] == mask, f"{label}: expected mask {mask}")
        proposed = turn["candidates"]
        require(isinstance(proposed, list) and len(proposed) <= 4, f"{label}: invalid candidates")
        require(all(isinstance(x, str) and len(x) == len(cells) and re.fullmatch("[A-Z]+", x)
                    for x in proposed), f"{label}: malformed candidate")
        require(len(proposed) == len(set(proposed)), f"{label}: repeated candidate")
        eligible = [candidate for candidate in proposed if all(
            observed == "." or observed == letter for observed, letter in zip(mask, candidate)
        )]
        guess = eligible[0] if eligible else ""
        require(turn["guess"] == guess, f"{label}: expected first eligible candidate {guess!r}")
        correct = guess == entries[word]["answer"]
        require(turn["correct"] is correct, f"{label}: incorrect outcome flag")
        if correct:
            confirmed.update(zip(cells, guess))
            solved += 1
            streak = 0
        else:
            streak += 1
        require(type(turn["streak"]) is int and turn["streak"] == streak,
                f"{label}: incorrect consecutive-miss count")
        attempts.append(dict(word=word, guess=guess))

    gave_up = streak == limit
    require(gave_up or not pending, f"{day} {persona}: play ended prematurely")
    expected = dict(persona=persona, attempts=attempts, words_solved=solved, gave_up=gave_up)
    require(result == expected, f"{day} {persona}: published play differs from replay")
    return solved


def verify_row(row, day, checker):
    puzzle = row["puzzle"]
    entries = {entry["id"]: entry for entry in puzzle["words"]}
    require(row["day"] == puzzle["news_date"] == day, f"{day}: dates do not match")
    require(len(entries) == len(puzzle["words"]) == 8, f"{day}: expected eight unique entries")
    require([p["persona"] for p in puzzle["plays"]] == list(LIMITS),
            f"{day}: expected the three persona plays in score order")
    require(row["traces"].keys() == LIMITS.keys(), f"{day}: missing or extra persona trace")
    scores = [verify_play(entries, row["traces"][persona], result, persona, day)
              for persona, result in zip(LIMITS, puzzle["plays"])]
    require(row["scores"] == scores, f"{day}: recorded scores differ from replay")
    if checker is not None:
        errors = checker(puzzle)
        require(not errors, f"{day}: puzzle checker rejected the puzzle: {errors}")


def verify_learning(row):
    day = row["day"]
    before, after, review = row["before"], row["after"], row["review"]
    require(before.keys() == after.keys(), f"{day}: creator policy fields changed")
    control = review["control"]
    changed = {key for key in before if key != "counts" and before[key] != after[key]}
    require(changed == (set() if control == "hold" else {control}),
            f"{day}: creator changes differ from the review")
    require(review["value"] == (None if control == "hold" else after[control]),
            f"{day}: creator value differs from the review")
    prior, updated = before["counts"], after["counts"]
    require(prior.keys() == updated.keys(), f"{day}: learning categories changed")
    increments = [(updated[key][0] - wins, updated[key][1] - trials)
                  for key, (wins, trials) in prior.items()]
    require(all(0 <= wins <= trials for wins, trials in increments),
            f"{day}: invalid learning count increments")
    require(sum(wins for wins, _ in increments) == sum(row["scores"]),
            f"{day}: learning solve increments differ from replay")
    require(sum(trials for _, trials in increments) == sum(map(len, row["traces"].values())),
            f"{day}: learning trial increments differ from replay")


def verify(root=ROOT):
    checker = None
    if (root / "check_puzzle.py").is_file():
        from check_puzzle import check
        checker = check

    home = root / "private" / "fast-eight"
    output = root / "submission-fast"
    frozen = read(home / "frozen.json")
    rows = []
    for index, day in enumerate(DATES):
        path = home / day
        row = read(path / "row.json")
        verify_row(row, day, checker)
        inputs = read(path / "inputs.json")
        require(inputs["day"] == day and inputs["before"] == row["before"],
                f"{day}: row differs from pinned inputs and policy")
        forecast = read(path / "forecast.json")
        require(forecast["expected"] == row["expected"] and forecast["boards"] == row["layouts"]
                and forecast["words"] == row["puzzle"]["words"],
                f"{day}: row differs from the pinned forecast")
        if rows:
            require(rows[-1]["after"] == row["before"], f"{day}: policy history is discontinuous")
        if index < LEARNING_GAMES:
            verify_learning(row)
        else:
            require(row["before"] == row["after"] == frozen and row["review"]["control"] == "hold"
                    and row["review"]["value"] is None, f"{day}: final policy was not frozen")
            final = output / f"final-{index - LEARNING_GAMES + 1}.json"
            require(read(final) == row["puzzle"], f"{final.name}: exported puzzle differs from cached row")
        rows.append(row)

    require(rows[LEARNING_GAMES - 1]["after"] == frozen, "Freeze differs from the fifth update")
    require({p.name for p in output.glob("final-*.json")} == {f"final-{i}.json" for i in (1, 2, 3)},
            "Expected exactly three final puzzle JSON files")
    lines = (output / "improvement.jsonl").read_text(encoding="utf-8-sig").splitlines()
    require(len(lines) == LEARNING_GAMES, "Expected exactly five improvement JSONL records")
    for i, (line, row) in enumerate(zip(lines, rows), 1):
        record = json.loads(line)
        require(isinstance(record, dict), f"Improvement line {i}: expected a JSON object")
        for key in ("day", "scores", "before", "after", "expected", "review"):
            require(record[key] == row[key], f"Improvement line {i}: {key} differs from cached row")
        require(record["round"] == i and record["phase"] == "Learning",
                f"Improvement line {i}: incorrect round or phase")
        puzzle = {**row["puzzle"], "puzzle_id": f"learning-{i}"}
        require(record["puzzle"] == puzzle, f"Improvement line {i}: puzzle differs from cached row")
        traces = {
            persona: [{**turn, "candidates": len(turn["candidates"])} for turn in trace]
            for persona, trace in row["traces"].items()
        }
        require(record["traces"] == traces, f"Improvement line {i}: traces differ from cached row")
    return rows, checker is not None


def main():
    try:
        rows, checked = verify()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
        raise SystemExit(f"Verification failed: {error}") from None
    checker_result = "puzzle checker passed for all eight games" if checked else "puzzle checker unavailable"
    print(f"Verified {len(rows)} cached games, 24 persona plays, the frozen policy, "
          f"three final puzzle exports, and five improvement records ({checker_result}).")


if __name__ == "__main__":
    main()
