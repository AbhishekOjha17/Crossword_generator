"""Export the fast experiment's public puzzles, evidence, and offline dashboard."""

import json

from daily.delivery import check_board, recount
from daily.player import LIMITS

PERSONAS = tuple(LIMITS)
LABELS = ("Sports", "Entertainment", "Current affairs")
# Archived submission/final-{1,2,3}.json, plays[*].words_solved.
V1_FINAL = {
    "2026-12-29": [6, 7, 6],
    "2026-12-30": [6, 6, 6],
    "2026-12-31": [6, 6, 6],
}


def in_band(scores):
    return all(5 <= score <= 6 for score in scores)


def gap(scores):
    return sum(max(0, 5 - score, score - 6) for score in scores)


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def public_puzzle(puzzle, identifier):
    return {
        "puzzle_id": identifier,
        "news_date": puzzle["news_date"],
        "grid": puzzle["grid"],
        "words": [
            {
                **{key: word[key] for key in (
                    "id", "row", "col", "direction", "answer", "clue", "topic"
                )},
                "source": {
                    key: word["source"][key] for key in ("title", "url", "published_date")
                },
            }
            for word in puzzle["words"]
        ],
        "plays": [
            {
                "persona": play["persona"],
                "attempts": [
                    {key: attempt[key] for key in ("word", "guess")}
                    for attempt in play["attempts"]
                ],
                "words_solved": play["words_solved"],
                "gave_up": play["gave_up"],
            }
            for play in puzzle["plays"]
        ],
    }


def round_record(row, index):
    learning = index < 5
    identifier = f"learning-{index + 1}" if learning else f"final-{index - 4}"
    puzzle = public_puzzle(row["puzzle"], identifier)
    check_board(puzzle)
    if puzzle["news_date"] != row["day"] or recount(puzzle) != list(row["scores"]):
        raise ValueError(f"Inconsistent day or play scores on {row['day']}")
    return {
        "day": row["day"],
        "round": index + 1 if learning else index - 4,
        "phase": "Learning" if learning else "Frozen",
        "scores": row["scores"],
        "in_band": in_band(row["scores"]),
        "gap": gap(row["scores"]),
        "before": row["before"],
        "after": row["after"],
        # [B1] compare the five settings, not the empirical counts that always move.
        "changed": any(row["before"][k] != row["after"][k]
                       for k in ("headlines", "depth", "direct", "focus", "links")),
        "review": {
            key: row["review"][key]
            for key in ("control", "value", "reason", "prediction")
            if key in row["review"]
        },
        "expected": row["expected"],
        # [B2] carry the ranker's predicted score per fan into the public record.
        "predicted": row.get("predicted"),
        "traces": {
            persona: [
                {
                    **{key: attempt[key] for key in ("word", "guess", "mask", "correct", "streak")},
                    "candidates": (
                        len(attempt["candidates"])
                        if isinstance(attempt["candidates"], (list, tuple, dict))
                        else attempt["candidates"] if type(attempt["candidates"]) is int else None
                    ),
                }
                for attempt in row["traces"][persona]
            ]
            for persona in PERSONAS
        },
        "puzzle": puzzle,
    }


def writeup(learning, frozen, calls):
    fit_days = ", ".join(row["day"] for row in learning)
    rates = [sum(row["in_band"] for row in group) for group in (learning, frozen)]
    paired = [row for row in frozen if row["day"] in V1_FINAL]
    overlaps = ", ".join(row["day"] for row in paired)
    comparison = (
        f"V1 hit the target on {sum(in_band(V1_FINAL[row['day']]) for row in paired)} "
        f"of {len(paired)} matched dates. V2 hit it on "
        f"{sum(row['in_band'] for row in paired)} of {len(paired)}. "
        f"The earlier V1 submission used {overlaps}. The evaluation dates were held "
        "out of this fresh V2 fit. The comparison is descriptive because V1 and V2 "
        "use different simulators."
        if paired else
        "The V1 archive used different evaluation dates, so there is no date-matched comparison."
    )
    lines = [
        "# Dubdub V2 · Five rounds of crossword feedback",
        "",
        f"The frozen creator met the target on **{rates[1]} of 3 evaluation days**. "
        "A board passes when Sports, Entertainment, and Current affairs each solve five or six of eight clues.",
        "",
        "| Evaluation date | Sports | Entertainment | Current affairs | All in range |",
        "|---|---:|---:|---:|---|",
    ]
    for row in frozen:
        scores = " | ".join(str(score) for score in row["scores"])
        lines.append(f"| {row['day']} | {scores} | {'Yes' if row['in_band'] else 'No'} |")
    lines += [
        "",
        "## How a round works",
        "",
        "Groq GPT-OSS 120B selects single-gap clue windows, checks them, and ranks candidate "
        "answers independently for each fan. Python validates and places eight answers in a connected "
        "9×9 grid. It ranks up to 450 layout attempts by the worst forecast distance from "
        "the target band, with empirical solve rates and priors for headline clues, details "
        "within a fan’s topic, and details outside that topic. Each player receives retrieved "
        "excerpts from the headlines and their own topic’s articles. Python plays through each "
        "ranked list using the crossing letters earned so far and stops after 3, 4, "
        "or 6 consecutive misses for Sports, Entertainment, or Current affairs respectively.",
        "",
        "## What the creator learned",
        "",
        f"The five fit dates were {fit_days}. The creator hit the target on {rates[0]} of 5 "
        f"learning days. Total distance from the target band was {learning[0]['gap']} in round "
        f"one and {learning[-1]['gap']} in round five. After each learning round, the "
        "model reviewer could adjust one of five controls (headlines, depth, directness, "
        "topic focus, or links) or keep the current settings. Observed solves and attempts "
        "update the rates even when the reviewer holds the settings. The learning log records "
        "each state before and after play. Rates and controls were frozen for evaluation.",
        "",
        "## How to read the comparison",
        "",
        comparison,
        "",
        f"The run used **{calls} Groq API calls**. The three-board sample measures simulated "
        "play. The dashboard compares each pre-play forecast with the actual guess sequence.",
    ]
    return "\n".join(lines) + "\n"


def export(out, rows, calls):
    if len(rows) != 8 or len({row["day"] for row in rows}) != 8:
        raise ValueError("Expected five learning and three evaluation rounds on distinct dates")
    records = [round_record(row, index) for index, row in enumerate(rows)]
    learning, frozen = records[:5], records[5:]
    frozen_state = learning[-1]["after"]
    if any(row["before"] != frozen_state or row["after"] != frozen_state for row in frozen):
        raise ValueError("Evaluation policy differs from the final learning state")
    data = compact_json({
        "rows": records, "calls": calls, "v1": V1_FINAL,
        "personas": PERSONAS, "labels": LABELS,
    }).translate(str.maketrans({"<": r"\u003c", ">": r"\u003e", "&": r"\u0026"}))
    out.mkdir(parents=True, exist_ok=True)
    for row in frozen:
        puzzle = row["puzzle"]
        (out / f"{puzzle['puzzle_id']}.json").write_text(
            json.dumps(puzzle, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
        )
    (out / "improvement.jsonl").write_text(
        "".join(compact_json(row) + "\n" for row in learning), encoding="utf8"
    )
    (out / "writeup.md").write_text(writeup(learning, frozen, calls), encoding="utf8")
    (out / "dashboard.html").write_text(HTML.replace("%%DATA%%", data), encoding="utf8")


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dubdub V2 · Crossword feedback</title>
<style>
:root {
  color-scheme: light;
  --ink: #183630; --paper: #f7f6ed; --card: #fffdf7; --muted: #526963;
  --rule: #d5dfd1; --mint: #e2f0df; --gold: #f1dfad; --error: #922e28;
  font-family: "Segoe UI", Arial, sans-serif; color: var(--ink); background: var(--paper);
}
* {box-sizing:border-box}
body {margin:0}
.header {color:#f8f6e9;background:#183a33}
.wrap {max-width:1160px;margin:auto;padding:0 clamp(16px,4vw,48px)}
header .wrap {padding-block:28px 36px}
.kicker {font-size:.76rem;text-transform:uppercase;letter-spacing:.16em;font-weight:800}
header .kicker {color:#b7dcc7}
h1,h2,h3,p {margin:0}
h1,h2 {font-family:Georgia,serif;letter-spacing:-.037em}
h1 {font-weight:normal;font-size:clamp(2.55rem,7vw,5rem);line-height:1.02;margin:12px 0}
header p {color:#dceadf;max-width:43rem;line-height:1.55}
.summary {display:grid;grid-template-columns:repeat(3,1fr);padding:20px 0;gap:12px}
.metric,.panel {background:var(--card);border:1px solid var(--rule);border-radius:14px}
.metric {padding:clamp(10px,2.4vw,22px)}
.metric strong {font:normal clamp(1.7rem,4vw,2.75rem)/1.1 Georgia,serif;display:block;margin-bottom:4px}
.metric span,.hint {color:var(--muted);font-size:.89rem;line-height:1.45}
.panel {padding:clamp(14px,2.5vw,26px);min-width:0;margin-bottom:16px}
.panels {display:grid;grid-template-columns:1fr 1fr;gap:16px}
h2 {font-size:clamp(1.65rem,3vw,2.35rem);margin-bottom:7px}
h3 {font-size:1rem}
button {font:inherit;cursor:pointer;padding:.5rem .7rem;border:1px solid #b8cbbd;border-radius:8px;color:var(--ink);background:#fffdf7}
button:hover {background:var(--mint)}
button[aria-pressed=true] {background:var(--ink);color:white;border-color:var(--ink)}
button:focus-visible,summary:focus-visible {outline:3px solid #a96019;outline-offset:3px}
.controls {display:flex;flex-wrap:wrap;gap:6px;margin:13px 0}
.group {display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.group + .group {margin-left:10px}
.group .kicker {margin-right:4px;color:var(--muted)}
.chart {width:100%;height:auto;display:block;overflow:visible;margin-block:9px;color:var(--ink)}
.chart text {font:12px "Segoe UI",Arial,sans-serif;fill:var(--muted)}
.key {display:flex;flex-wrap:wrap;gap:8px 13px;margin-top:9px;font-size:.78rem}
.key span {display:inline-flex;gap:5px;align-items:center}
.dot {border-radius:50%;width:9px;height:9px;display:inline-block}
table {border-collapse:collapse;width:100%;text-align:left;font-size:.88rem}
td,th {border-bottom:1px solid var(--rule);padding:8px 5px;vertical-align:top}
th {font-size:.77rem}
th:first-child,td:first-child {padding-left:0}
table + p {margin-top:10px}
.pass {color:#186443}
.fail {color:var(--error)}
.replay {display:grid;grid-template-columns:minmax(170px,.83fr) minmax(0,1.55fr);gap:20px;margin-top:16px;align-items:start}
.board {display:grid;grid-template-columns:repeat(9,1fr);gap:2px;max-width:390px;background:#183a33;padding:5px;border-radius:8px}
.cell {aspect-ratio:1;background:#fffdf7;display:grid;place-items:center;position:relative;font-weight:750;font-family:ui-monospace,monospace;font-size:clamp(.76rem,2vw,1.08rem)}
.cell small {font:normal clamp(.48rem,1vw,.68rem) "Segoe UI",Arial,sans-serif;position:absolute;top:1px;left:2px}
.block {background:#183a33}
.cell.earned {background:#c7e4ce}
.cell.active {box-shadow:inset 0 0 0 2px #b16b18;background:#f9e9bb}
.stats {display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.tag {background:var(--mint);display:inline-block;padding:4px 8px;font-size:.76rem;border-radius:20px;white-space:nowrap}
.tag.miss {background:#f7e3db;color:#802f2a}
.tag.neutral {background:#eeece3;color:#575d54}
.tag.unexpected {background:var(--gold)}
.clues {display:grid;gap:5px}
.clue {padding:7px 0;display:grid;grid-template-columns:2em 1fr auto;align-items:start;gap:7px;border-bottom:1px solid var(--rule);font-size:.87rem}
.clue .id {font-weight:bold}
.clue a {font-size:.73rem;color:#32634c}
.clue .answer {display:block;color:var(--muted);font-size:.79rem;margin-top:3px}
.play-controls {display:flex;align-items:center;gap:6px;margin:10px 0}
.play-controls span {flex:1;font-size:.85rem;line-height:1.35}
button:disabled {opacity:.45;cursor:default}
.review {margin-top:14px;border-top:1px solid var(--rule);padding-top:11px}
summary {cursor:pointer;font-weight:700}
.review p {margin:8px 0}
.states {display:grid;grid-template-columns:1fr 1fr;gap:10px}
pre {overflow:auto;font-size:.77rem;background:#f0f4ec;padding:9px;border-radius:6px}
footer {padding-bottom:25px}
@media(max-width:780px) {.panels {grid-template-columns:1fr;gap:0}.group + .group {margin-left:0}}
@media(max-width:520px) {.replay {grid-template-columns:1fr}.board {max-width:320px}.clue {font-size:.8rem}.tag {font-size:.68rem}}
</style>
</head>
<body>
<header class="header"><div class="wrap">
  <p class="kicker">Dubdub · Creator experiment</p>
  <h1>Crossword feedback</h1>
  <p>Five rounds to tune the creator, three dates to test it. The target is five or six words solved by each of three simulated news readers.</p>
</div></header>
<main class="wrap">
  <section class="summary" aria-label="Run summary">
    <div class="metric"><strong id="finalMetric"></strong><span>Frozen days in range</span></div>
    <div class="metric"><strong id="learningMetric"></strong><span>Learning days in range</span></div>
    <div class="metric"><strong id="calls"></strong><span>Groq API calls</span></div>
  </section>
  <div class="panels">
    <section class="panel" aria-labelledby="curveTitle">
      <h2 id="curveTitle">Learning curve</h2>
      <p class="hint">Words solved in each of the five feedback rounds.</p>
      <svg id="curve" class="chart" viewBox="0 0 420 175" role="img"></svg>
      <div id="legend" class="key"></div>
    </section>
    <section class="panel" aria-labelledby="compareTitle">
      <h2 id="compareTitle">Frozen scorecard</h2>
      <table><thead><tr><th scope="col">News date</th><th scope="col">V2 scores</th><th scope="col">V1 scores</th><th scope="col">V2 in range</th></tr></thead><tbody id="comparison"></tbody></table>
      <p class="hint">Scores are ordered Sports, Entertainment, Current affairs.</p>
      <p class="hint" id="overlap"></p>
    </section>
  </div>
  <section class="panel" aria-labelledby="replayTitle">
    <h2 id="replayTitle">Replay a board</h2>
    <div id="rounds" class="controls" aria-label="Select a round"></div>
    <div id="fans" class="controls" aria-label="Select a reader"></div>
    <div id="score" class="stats" aria-live="polite"></div>
    <div class="replay">
      <div>
        <div id="board" class="board" role="img"></div>
        <div class="play-controls">
          <button id="prev" type="button" aria-label="Previous guess">←</button>
          <span id="step" aria-live="polite"></span>
          <button id="next" type="button" aria-label="Next guess">→</button>
        </div>
        <button id="reset" type="button">Start replay</button>
      </div>
      <div id="clues" class="clues" aria-label="Clue outcomes"></div>
    </div>
    <details class="review">
      <summary>Creator decision and state</summary>
      <p id="decision"></p><p id="reason" class="hint"></p><p id="prediction" class="hint"></p>
      <div class="states"><div><h3>Before</h3><pre id="before"></pre></div><div><h3>After</h3><pre id="after"></pre></div></div>
    </details>
  </section>
</main>
<footer class="wrap hint">Forecasts are recorded before play. Scores and clue outcomes come from the simulator’s actual guesses.</footer>
<script type="application/json" id="run-data">%%DATA%%</script>
<script>
"use strict";
const {rows, calls, v1, personas, labels} = JSON.parse(document.getElementById("run-data").textContent);
const colors = ["#ad591c", "#76508f", "#28745d"];
const learning = rows.slice(0, 5);
const frozen = rows.slice(5);
const byId = id => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value; };
const el = (tag, value = "", kind = "") => {
  const node = document.createElement(tag);
  node.textContent = value;
  if (kind) node.className = kind;
  return node;
};
const displayDate = day => new Intl.DateTimeFormat("en", {month:"short", day:"numeric", timeZone:"UTC"})
  .format(new Date(day + "T00:00:00Z"));
const hitCount = group => group.filter(row => row.in_band).length;
text("finalMetric", hitCount(frozen) + " / 3");
text("learningMetric", hitCount(learning) + " / 5");
text("calls", calls);
for (const row of frozen) {
  const tr = el("tr");
  const day = el("th", row.day);
  day.scope = "row";
  tr.append(day, el("td", row.scores.join(" / ")), el("td", v1[row.day]?.join(" / ") ?? "—"),
    el("td", row.in_band ? "Yes" : "No", row.in_band ? "pass" : "fail"));
  byId("comparison").append(tr);
}
const paired = frozen.filter(row => v1[row.day]);
const v1Hits = paired.filter(row => v1[row.day].every(score => score >= 5 && score <= 6)).length;
text("overlap", paired.length ?
  "Matched dates (" + paired.map(row => displayDate(row.day)).join(", ") + ") also appeared in V1. " +
  "They were held out of the fresh V2 fit. V1 passed " + v1Hits + " of " + paired.length +
  " and V2 passed " + hitCount(paired) + " of " + paired.length + ". The simulators differ." :
  "The V1 archive has no scores for these dates.");
const svg = (tag, attrs, value = "") => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, attr] of Object.entries(attrs)) node.setAttribute(key, attr);
  node.textContent = value;
  byId("curve").append(node);
  return node;
};
const x = idx => 60 + idx * 78;
const y = score => 145 - score * 16;
byId("curve").setAttribute("aria-label", learning.map(row =>
  "Round " + row.round + " " + row.day + ", " + labels.map((label, i) => label + " " + row.scores[i]).join(", ")
).join(". "));
svg("rect", {x:38, y:y(6) - 5, width:365, height:26, rx:4, fill:"#e2f0df"});
for (const tick of [0, 2, 4, 5, 6, 8]) {
  svg("line", {x1:38, x2:403, y1:y(tick), y2:y(tick), stroke:"#d5dfd1"});
  svg("text", {x:20, y:y(tick) + 4}, tick);
}
learning.forEach((row, idx) => svg("text", {x:x(idx), y:166, "text-anchor":"middle"}, displayDate(row.day)));
labels.forEach((label, fan) => {
  const offset = (fan - 1) * 4;
  svg("polyline", {
    points:learning.map((row, idx) => [x(idx) + offset, y(row.scores[fan])].join(",")).join(" "),
    fill:"none", stroke:colors[fan], "stroke-width":"2.3",
    "stroke-dasharray":fan === 1 ? "6 3" : fan === 2 ? "2 3" : ""
  });
  learning.forEach((row, idx) => {
    const point = svg("circle", {cx:x(idx) + offset, cy:y(row.scores[fan]), r:4, fill:colors[fan], stroke:"#fffdf7"});
    const tip = document.createElementNS("http://www.w3.org/2000/svg", "title");
    tip.textContent = label + " · " + displayDate(row.day) + " · " + row.scores[fan] + " solved";
    point.append(tip);
  });
  const item = el("span");
  const dot = el("i", "", "dot");
  dot.style.backgroundColor = colors[fan];
  item.append(dot, label);
  byId("legend").append(item);
});
byId("legend").append(el("span", "Shaded area · target band"));

let activeRound = 5;
let activeFan = 0;
let step = Infinity;
const current = () => rows[activeRound];
const trace = () => current().traces[personas[activeFan]];
const control = (value, select, location, id) => {
  const button = el("button", value);
  button.type = "button";
  button.dataset.index = id;
  button.addEventListener("click", select);
  location.append(button);
};
for (const phase of ["Learning","Frozen"]) {
  const group = el("div", "", "group");
  group.append(el("span", phase, "kicker"));
  rows.forEach((row, i) => {
    if (row.phase !== phase) return;
    control(displayDate(row.day), () => { activeRound = i; step = Infinity; render(); }, group, i);
  });
  byId("rounds").append(group);
}
labels.forEach((name, i) =>
  control(name, () => { activeFan = i; step = Infinity; render(); }, byId("fans"), i)
);
byId("prev").addEventListener("click", () => { step = Math.max(0, Math.min(step, trace().length) - 1); render(); });
byId("next").addEventListener("click", () => { step = Math.min(trace().length, step + 1); render(); });
byId("reset").addEventListener("click", () => { step = 0; render(); });
function locations(word) {
  return [...word.answer].map((_, i) => {
    const row = word.row - 1 + (word.direction === "down" ? i : 0);
    const col = word.col - 1 + (word.direction === "across" ? i : 0);
    return row * 9 + col;
  });
}
function render() {
  for (const [id, active] of [["rounds", activeRound], ["fans", activeFan]]) {
    for (const button of byId(id).querySelectorAll("button")) {
      button.setAttribute("aria-pressed", Number(button.dataset.index) === active);
    }
  }
  const row = current();
  const persona = personas[activeFan];
  const guesses = trace();
  const seen = guesses.slice(0, step);
  const expected = new Set(row.expected[persona]);
  const attempts = new Map(seen.map(attempt => [attempt.word, attempt]));
  const solved = seen.filter(attempt => attempt.correct).length;
  const tag = (label, kind = "") => el("span", label, "tag " + kind);
  byId("score").replaceChildren(tag(expected.size + " expected"), tag(solved + " solved so far"),
    tag(row.scores[activeFan] + " final", row.scores[activeFan] >= 5 && row.scores[activeFan] <= 6 ? "" : "miss"));
  const latest = seen.at(-1);
  const words = row.puzzle.words;
  const active = new Set(latest ? locations(words.find(word => word.id === latest.word)) : []);
  const letters = new Set(words.filter(word => attempts.get(word.id)?.correct).flatMap(locations));
  const numbers = new Map(words.map(word => [(word.row - 1) * 9 + word.col - 1, word.id.slice(0, -1)]));
  const board = byId("board");
  board.replaceChildren();
  board.setAttribute("aria-label", "Crossword after " + seen.length + " guesses, " + solved + " solved");
  [...row.puzzle.grid.join("")].forEach((letter, index) => {
    const blocked = letter === "#";
    const cell = el("span", letters.has(index) ? letter : "",
      "cell" + (blocked ? " block" : "") + (letters.has(index) ? " earned" : "") + (active.has(index) ? " active" : ""));
    if (numbers.has(index)) cell.append(el("small", numbers.get(index)));
    cell.setAttribute("aria-hidden", "true");
    board.append(cell);
  });
  const clues = byId("clues");
  clues.replaceChildren();
  for (const word of words) {
    const attempt = attempts.get(word.id);
    const clue = el("div", "", "clue");
    const copy = el("div", word.clue);
    if (attempt) {
      copy.append(el("span", "Guess " + (attempt.guess || "—") + " · mask " + attempt.mask, "answer"));
    }
    const source = new URL(word.source.url);
    if (source.protocol === "https:" && source.hostname === "www.theguardian.com") {
      const link = el("a", "Source");
      link.href = source.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.setAttribute("aria-label", "Source for clue " + word.id);
      copy.append(link);
    }
    const forecast = expected.has(word.id);
    let outcome = forecast ? "Expected solve" : "Expected miss";
    let kind = "neutral";
    if (attempt) {
      outcome = forecast ?
        (attempt.correct ? "Expected solve · hit" : "Expected solve · miss") :
        (attempt.correct ? "Expected miss · hit" : "Expected miss · miss");
      kind = attempt.correct ? (forecast ? "" : "unexpected") : (forecast ? "miss" : "neutral");
    } else if (seen.length === guesses.length) {
      outcome += " · unreached";
    }
    clue.append(el("span", word.id, "id"), copy, tag(outcome, kind));
    clues.append(clue);
  }
  text("step", latest ?
    "Guess " + seen.length + " of " + guesses.length + " · " + latest.word +
    " · " + (latest.correct ? "hit" : "miss streak " + latest.streak) :
    "Before the first guess");
  byId("prev").disabled = !seen.length;
  byId("next").disabled = seen.length >= guesses.length;
  const review = row.review;
  text("decision", row.phase === "Frozen" ? "Policy frozen" :
    review.control === "hold" ? "Held settings" : String(review.control ?? "Control") + " → " + String(review.value ?? ""));
  const reason = typeof review.reason === "string" ? review.reason.trim() : "";
  const prediction = typeof review.prediction === "string" ? review.prediction.trim() : "";
  text("reason", row.phase === "Frozen" ? "Rates and controls were locked before evaluation." :
    !reason || /^short diagnosis[.!]?$/i.test(reason) ? "No substantive explanation returned." : reason);
  text("prediction", row.phase === "Frozen" ? "" :
    !prediction || /^next scores or effect[.!]?$/i.test(prediction) ?
      "No forecast supplied." : "Prediction · " + prediction);
  text("before", JSON.stringify(row.before, null, 2));
  text("after", JSON.stringify(row.after, null, 2));
}
render();
</script>
</body>
</html>
"""
