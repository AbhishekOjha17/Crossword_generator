"""Chronological runs, immutable checkpoints and matched held-out evaluation."""

import argparse
from dataclasses import asdict

from daily import engine, recent
from daily.grid import layouts, publish
from daily.news import ROOT, digest, extract
from daily.player import replay

from . import sources
from .creator import START
from .dashboard import render
from .game import game
from .provider import MODEL, Groq, Paused, read, save, tokenizer
from .simulator import Simulator

HOME = ROOT / "private" / "v2"


def pinned(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"Frozen artifact mismatch at {path.name}")
    else:
        save(path, value)


def code_id():
    files = [
        p
        for p in (ROOT / "v2").glob("*.py")
        if not p.name.startswith("test_")
        and p.stem not in {"dashboard", "replay", "attention_study"}
    ]
    files += [
        ROOT / "daily" / (name + ".py")
        for name in ("engine", "grid", "player", "news", "recent")
    ]
    return digest(
        {
            p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8-sig")
            for p in files
        }
    )


def validate_split(days):
    dates = [d[0] for d in days]
    if (
        len(days) != 33
        or len(set(dates)) != 33
        or dates != sorted(dates)
        or set(dates) & set(recent.TRAIN + recent.FINAL)
    ):
        raise ValueError("Expected 30 new learning dates and 3 distinct later dates")
    return dates


def v1(day_data, state, learn):
    day, stories, _ = day_data
    slots = engine.select(layouts(extract(stories), day), state)
    puzzle, audit = publish(slots, day, "v1-matched-" + day)
    puzzle["plays"], trace = replay(puzzle, stories)
    engine.verify(puzzle, stories)
    after = engine.update(state, puzzle, audit, trace) if learn else state
    return dict(
        day=day, scores=engine.scores(puzzle["plays"]), before=state, after=after
    )


def compact(row):
    """Safe local visualization subset. No raw sources, keys, excerpts, or provider envelopes."""
    core = {
        k: row[k]
        for k in (
            "day",
            "scores",
            "plans",
            "memory",
            "before",
            "after",
            "review",
            "routes",
        )
    }
    core.update({k: row[k] for k in ("grid", "memory_tags", "layout") if k in row})
    core["entries"] = [
        {k: v for k, v in e.items() if k != "span"} for e in row["entries"]
    ]
    core["traces"] = {
        who: [{k: v for k, v in t.items() if k != "citations"} for t in trace]
        for who, trace in row["traces"].items()
    }
    if row.get("choice"):
        core["layout_choice"] = {
            k: row["choice"][k] for k in ("selected", "reason", "alternatives")
        }
    return core


def summary(rows):
    gaps = [sum(max(0, 5 - x, x - 6) for x in r["scores"]) for r in rows]
    hits = [i + 1 for i, x in enumerate(gaps) if x == 0]
    return dict(
        days=len(gaps),
        wins=len(hits),
        first_hit=next(iter(hits), None),
        first_consecutive_pair=next((i for i in hits if i - 1 in hits), None),
        gap=sum(gaps),
        mean_gap=sum(gaps) / len(gaps) if gaps else None,
    )


def report(out, rows, tests, simulated, label):
    data = dict(
        label=label,
        simulated=simulated,
        rounds=[compact(r) for r in rows],
        tests=tests,
        summary=summary(rows),
    )
    save(out / "report.json", data)
    (out / "dashboard.html").write_text(render(data), encoding="utf8")


def run(days, ask, out, counter, stage="test", mode="weighted", fraction=0.12):
    dates = validate_split(days)
    manifest = dict(
        days=dates[:30],
        test=dates[30:],
        mode=mode,
        fraction=fraction,
        code=code_id(),
        model="offline-smoke" if ask.simulated else MODEL,
        counter="o200k_harmony" if counter else "byte-estimate",
        inputs=[
            digest([[asdict(a) for a in stories], html]) for _, stories, html in days
        ],
        start=START,
    )
    pinned(out / "protocol.json", manifest)
    protocol = digest(manifest)
    rows, tests = [], []

    def refresh():
        report(out, rows, tests, ask.simulated, "Chronological comparison · " + mode)

    def one(snapshot, state, arm, learn):
        day = snapshot[0]
        folder = out / arm / day
        path = folder / "round.json"
        if path.exists():
            result = read(path)
            if not (
                result["before"] == state
                and result["day"] == day
                and result["snapshot"] == digest([asdict(s) for s in snapshot[1]])
            ):
                raise ValueError(
                    "Saved round disagrees with its input or preceding policy"
                )
        else:
            ask.scope = digest([protocol, day, state])
            result = game(
                snapshot,
                state,
                ask,
                folder,
                counter,
                learn=learn,
                mode=mode,
                fraction=fraction,
            )
        if not learn and state != result["after"]:
            raise ValueError("A frozen creator changed during evaluation")
        pinned(
            folder / "receipt.json",
            dict(
                record=digest(result),
                protocol=protocol,
                puzzle=digest(read(folder / "puzzle.json")),
            ),
        )
        print(arm, day, result["scores"], result["review"]["control"], flush=True)
        return result

    frozen = {}

    def freeze(arm, history):
        item = dict(
            protocol=protocol,
            arm=arm,
            state=history[-1]["after"] if history else START,
            history=digest(history),
            dates=[x["day"] for x in history],
        )
        pinned(out / "frozen" / (arm + ".json"), item)
        frozen[arm] = item["state"]

    freeze("initial", [])
    stop = 5 if stage == "five" else 30
    for i, snap in enumerate(days[:stop], 1):
        rows.append(one(snap, rows[-1]["after"] if rows else START, "learn", True))
        if i in (1, 5, 30):
            freeze("day-" + str(i), rows)
        refresh()
    if stage == "five":
        return rows, tests
    recent_rows = []
    for snap in days[25:30]:
        recent_rows.append(
            one(
                snap,
                recent_rows[-1]["after"] if recent_rows else START,
                "recent-five",
                True,
            )
        )
    freeze("recent-five", recent_rows)
    v1_rows = []
    for snap in days[:5]:
        v1_rows.append(v1(snap, v1_rows[-1]["after"] if v1_rows else engine.BASE, True))
    pinned(out / "frozen" / "v1-matched.json", v1_rows)
    if stage == "thirty":
        return rows, tests
    for snap in days[30:]:
        day = snap[0]
        control = v1(snap, v1_rows[-1]["after"], False)
        tests.append(dict(day=day, arm="V1 matched", scores=control["scores"]))
        for arm, state in frozen.items():
            record = one(snap, state, "test-" + arm, False)
            tests.append(dict(day=day, arm=arm, scores=record["scores"]))
            refresh()
    save(
        out / "metrics.json",
        dict(
            v1_learning=summary(v1_rows),
            first_five=summary(rows[:5]),
            thirty=summary(rows),
            last_five=summary(rows[25:]),
            recent_five=summary(recent_rows),
            frozen={
                a: summary([t for t in tests if t["arm"] == a])
                for a in ["V1 matched", *frozen]
            },
        ),
    )
    return rows, tests


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=["pilot", "five", "thirty", "test"])
    cli.add_argument(
        "--groq-free", action="store_true", help="Use a confirmed free Groq account"
    )
    cli.add_argument("--calls", type=int, default=90)
    cli.add_argument(
        "--mode",
        choices=["weighted", "lead", "uniform", "full", "none"],
        default="weighted",
    )
    cli.add_argument("--fraction", type=float, choices=[0.06, 0.12, 0.24], default=0.12)
    cli.add_argument(
        "--exact",
        action="store_true",
        help="Use the hosted tokenizer for offline checks too",
    )
    args = cli.parse_args()
    label = "groq" if args.groq_free else "smoke"
    kind = "pilot" if args.stage == "pilot" else "experiment"
    out = HOME / label / (kind + "-" + args.mode + "-" + str(args.fraction))
    c = tokenizer(ROOT) if args.groq_free or args.exact else None
    ask = Groq(ROOT, out / "cache", c, args.calls) if args.groq_free else Simulator()
    if args.stage == "pilot":
        day = recent.TRAIN[1]
        data = (day, recent.read_day(day, set()), {})
        row = game(data, START, ask, out, c, mode=args.mode, fraction=args.fraction)
        report(
            out, [row], [], ask.simulated, "Development pilot · excluded from training"
        )
    else:
        run(
            list(sources.snapshots()), ask, out, c, args.stage, args.mode, args.fraction
        )
    print(out / "dashboard.html")


if __name__ == "__main__":
    try:
        main()
    except Paused as err:
        raise SystemExit(str(err)) from None
