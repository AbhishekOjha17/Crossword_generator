"""A partial report never assigns a score to an unfinished player."""
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

from daily.news import digest
from daily.player import LIMITS
from v2.experiment import compact
from v2.play import compare_route
from v2.dashboard import render
from v2.provider import read

IST = timezone(timedelta(hours=5, minutes=30))
ARMS = ("V1 matched", "initial", "day-1", "day-5", "day-30", "recent-five")


def stamp(ts=None):
    date = datetime.now(IST) if ts is None else datetime.fromtimestamp(ts, IST)
    return date.strftime("%Y-%m-%d %H:%M:%S IST")


def write(path, value):
    temp = path.with_suffix(".part")
    temp.write_text(value, encoding="utf8")
    os.replace(temp, path)


def public_round(folder):
    record = read(folder / "round.json")
    receipt = read(folder / "receipt.json")
    if digest(record) != receipt["record"] or digest(read(folder / "puzzle.json")) != receipt["puzzle"]:
        raise ValueError("Invalid receipt")
    return compact(record)


def partial(folder):
    row = read(folder / "preplay.json")
    traces = {fan: read(folder / (fan + ".json")) for fan in LIMITS
              if (folder / (fan + ".json")).exists()}
    row.update(
        scores=[sum(t["correct"] for t in traces[fan]) if fan in traces else "—" for fan in LIMITS],
        traces=traces,
        routes={fan: compare_route(row["plans"][fan], t) for fan, t in traces.items()},
        review={"status": "Pending. No change has been applied."},
        after={},
    )
    return compact(row)


def gap(scores):
    return sum(max(0, 5 - x, x - 6) for x in scores)


def final_table(tests, protocol):
    results = {(r["day"], r["arm"]): r["scores"] for r in tests}
    dates = protocol["test"]
    if len(tests) != 3 * len(ARMS) or set(results) != {(d, a) for d in dates for a in ARMS}:
        raise ValueError("Incomplete frozen comparison")
    lines = ["## Frozen games", "", "| Policy | " + " | ".join(dates) + " | In range | Total gap |",
             "|---|---|---|---|---:|---:|"]
    for arm in ARMS:
        values = [results[d, arm] for d in dates]
        cells = [" / ".join(map(str, v)) for v in values]
        lines.append(f"| {arm} | " + " | ".join(cells) +
                     f" | {sum(gap(v)==0 for v in values)}/3 | {sum(map(gap,values))} |")
    diffs = [gap(results[d, "day-30"]) - gap(results[d, "day-5"]) for d in dates]
    lines += ["", f"Compared with the five-day policy, the thirty-day policy had a smaller gap on "
              f"{sum(n<0 for n in diffs)} dates, an equal gap on {diffs.count(0)} and a larger "
              f"gap on {sum(n>0 for n in diffs)}. Three dates give a descriptive comparison only.",
              "", "These were model players. Enjoyment still requires human testing."]
    return lines


def snapshot(out, status, *, complete=False):
    protocol = read(out / "protocol.json")
    rounds = []
    for day in protocol["days"]:
        folder = out / "learn" / day
        if not (folder / "receipt.json").exists():
            break
        rounds.append(public_round(folder))
    n = len(rounds)
    recent = len(list((out / "recent-five").glob("*/receipt.json")))
    frozen = [f.stem for f in (out / "frozen").glob("*.json")]
    tests = read(out / "report.json")["tests"] if (out / "report.json").exists() else []
    if complete and (n != 30 or recent != 5 or not (out / "metrics.json").exists()):
        raise ValueError("Missing finished rounds")
    lines = ["# Hosted learning · Five days vs thirty", "", f"**{status}**", "",
             f"Updated {stamp()}. Completed learning days **{n}/30**. Recent-five control **{recent}/5**.",
             "", "Saved policies — " + ", ".join(sorted(frozen)) + ".",
             "", "Scores are Sports / Entertainment / Current affairs. Each fan should solve five or six. "
             "The gap adds the distance outside that range for each fan. Lower is better.",
             "", "[Inspect the games](live.html) · [Issue log](ISSUES.md)", ""]
    if n:
        lines += ["## Learning history", "",
                  "| Day | Predicted | Played | Correctly predicted solves / predicted | Gap | Review |",
                  "|---|---|---|---:|---:|---|"]
        for row in rounds:
            preds = [row["plans"][fan]["solves"] for fan in LIMITS]
            matched = sum(sum(t["correct"] and t["word"] in pred for t in row["traces"][fan])
                          for fan,pred in zip(LIMITS,preds))
            changed = row["review"]["control"]
            note = "hold" if changed=="hold" else f'{changed} {row["before"][changed]} → {row["after"][changed]}'
            lines.append(f'| {row["day"]} | {"/".join(str(len(x)) for x in preds)} | '
                         f'{"/".join(map(str,row["scores"]))} | {matched}/{sum(map(len,preds))} | '
                         f'{gap(row["scores"])} | {note} |')
        lines.extend(["", "First day in range — " + next(
            (str(i) for i,r in enumerate(rounds, 1) if not gap(r["scores"])), "none so far") + "."])
    if n < 30:
        folder = out / "learn" / protocol["days"][n]
        if (folder/"preplay.json").exists():
            pending = partial(folder)
            rounds.append(pending)
            lines += ["", "## In progress", "", f'{pending["day"]} · ' +
                      " / ".join(map(str,pending["scores"])) +
                      ". Only completed fans have scores. This day is excluded from the totals."]
    if complete:
        lines.extend(["",*final_table(tests,protocol)])
    else:
        lines.extend(["", "A comparison requires both frozen policies and all three matched test dates."])
    html = render(dict(label="Groq · GPT-OSS 120B · Hosted learning",simulated=False,
                       auditNote=status,rounds=rounds,tests=tests))
    if any(needle in html for needle in ('"span":','"citations":','"excerpts":','gsk_')):
        raise ValueError("Report contains non-public fields")
    return "\n".join(lines)+"\n",html

