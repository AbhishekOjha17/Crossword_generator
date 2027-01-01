"""Render a standalone, offline Dubdub V2 training and evaluation report."""

import json

HISTORICAL = (
    ("2026-12-22", [8, 7, 7]),
    ("2026-12-23", [6, 5, 5]),
    ("2026-12-24", [6, 6, 6]),
    ("2026-12-27", [6, 6, 6]),
    ("2026-12-28", [6, 6, 6]),
)


def render(report: dict) -> str:
    """Return HTML with the supplied report embedded as inert, escaped JSON."""
    payload = json.dumps({"v2": report, "v1": HISTORICAL}, ensure_ascii=True)
    payload = (
        payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    )
    before, after = PAGE.split("REPORT_PAYLOAD", 1)
    return before + payload + after


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dubdub · V2 training and replay</title>
<style>
:root{--paper:#f6f5ef;--ink:#172f2c;--green:#086853;--line:#d9dfd9;--muted:#4f6961;--rust:#a54823}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 'Segoe UI',system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{width:min(1120px,94%);margin:auto;padding:24px 0 56px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line);padding-bottom:14px}.brand{display:flex;align-items:center;gap:9px;font-weight:750}.mark{display:grid;grid-template-columns:repeat(3,5px);gap:2px;background:#124c40;padding:4px;border-radius:4px}.mark i{aspect-ratio:1;background:#f8f5ea}.mark i:nth-child(3n){opacity:0}.mark i:nth-child(4){background:#feb775}
h1,h2,h3,p,dl,dd{margin:0}h1,h2{font-family:Georgia,serif;font-weight:400;letter-spacing:-.045em;line-height:1.08}h1{font-size:clamp(36px,6vw,63px);margin:18px 0 8px}h2{font-size:clamp(27px,4vw,37px)}h3{font-size:17px;line-height:1.3}
p{color:var(--muted);margin-top:5px}.mono,small,dt{font:650 12px/1.4 Consolas,monospace;color:var(--muted);text-transform:uppercase;letter-spacing:.07em}.hero{margin-bottom:22px}.notice{margin-top:14px;padding:11px 14px;border:1px solid #daaa8c;border-radius:8px;background:#fae7d7;color:#723916;font-weight:650}.card{background:#fff;border:1px solid var(--line);border-radius:14px;margin:14px 0;padding:clamp(14px,3vw,25px);min-width:0}.row{display:flex;justify-content:space-between;align-items:start;gap:12px;flex-wrap:wrap}.switch,.legend{display:flex;gap:8px;flex-wrap:wrap}
button{font:inherit;color:inherit;border:1px solid #bacac3;border-radius:8px;background:white;padding:7px 12px;cursor:pointer}button:hover{border-color:var(--green)}button[aria-pressed=true]{background:#124c40;color:white;border-color:#124c40}button:focus-visible,summary:focus-visible,.table-wrap:focus-visible{outline:3px solid var(--rust);outline-offset:2px}
.legend{font-size:13px;color:var(--muted);gap:18px;margin-top:12px}.legend i{display:inline-block;width:18px;border-top:3px solid var(--green);margin:0 6px 3px 0}.legend .v1{border-top:2px dashed var(--rust)}
.plot{width:100%;height:150px;display:block;margin-top:12px;overflow:visible}.plot text{fill:var(--muted);font:12px 'Segoe UI',sans-serif}.plot line{stroke:#dce5df}.plot path{fill:none;stroke-width:2.5;vector-effect:non-scaling-stroke}
.reference-section{padding-top:10px;margin-top:12px;border-top:1px solid var(--line)}.reference-section p{margin:2px 0 0}.reference-section small{color:var(--rust)}.stage-note{margin-top:8px;color:var(--green)}
.rounds{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px;margin-top:12px}.rounds button{display:grid;gap:2px;justify-items:start;align-content:start;text-align:left;padding:8px}.rounds button small{color:inherit;letter-spacing:0}.rounds button strong{font-size:17px}.historical{margin-top:13px;font-size:13px}.historical summary{padding:6px 0}.historical p{margin-top:0}.reference{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;margin-top:8px}.reference div{padding:6px 4px;text-align:center;background:#faf2ea;border-radius:6px}.reference b,.reference small{display:block}.reference small{color:var(--rust);letter-spacing:0}.metrics,.path-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:14px}.metrics div,.path-grid div{padding:10px 12px;background:#eef4ef;border-radius:8px}.metrics strong{display:block;font-family:Georgia,serif;font-size:24px;color:var(--green)}.path-grid dd{margin-top:4px}.path-grid div,.review dd{overflow-wrap:anywhere}
details{border-top:1px solid var(--line);margin-top:12px}summary{padding:12px 0;cursor:pointer;font-weight:650}.panel-section{border-top:1px solid var(--line);padding-top:14px;margin-top:18px}.table-wrap{overflow:auto;margin-top:8px}table{border-collapse:collapse;width:100%;text-align:left;font-size:14px}th,td{border-bottom:1px solid #e4ebe6;padding:7px 12px 7px 0;vertical-align:top}th{color:var(--muted);font-size:12px}td:last-child,th:last-child{padding-right:0}td{overflow-wrap:anywhere}.trace table{min-width:650px}.correct{color:var(--green)}.miss{color:var(--rust)}[hidden]{display:none!important}.subtle{font-size:13px}.review{display:grid;gap:8px;margin-top:8px}.review dt{margin-top:6px}
.entry-audit{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:6px;margin:9px 0 14px}.entry-audit article{border:1px solid var(--line);border-radius:8px;padding:8px 10px;overflow-wrap:anywhere}.entry-audit strong{font-size:14px}.entry-audit p{font-size:12px;margin-top:3px}.entry-audit .access{color:var(--ink)}.board-display{display:flex;align-items:flex-start;gap:14px;flex-wrap:wrap}.board-display .table-wrap{flex:1 1 330px;min-width:0}.board-grid{display:grid;gap:1px;background:#214136;border:2px solid #214136;border-radius:4px;margin:9px 0 2px;width:min(192px,100%)}.cell{display:grid;place-items:center;aspect-ratio:1;min-width:0;font:700 clamp(7px,2vw,13px)/1 Consolas,monospace;background:#f2f6ee}.cell.block{background:#214136}
@media(max-width:580px){main{padding-top:14px}.rounds{grid-template-columns:repeat(auto-fit,minmax(88px,1fr))}.rounds button{padding:7px}.metrics div,.path-grid div{padding:7px}.path-grid{grid-template-columns:1fr}.plot{height:120px}th,td{padding-right:8px}.trace .table-wrap{box-shadow:inset -9px 0 8px -10px #174f40}}
</style></head><body><main>
<header><div class="brand"><span class="mark" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></span>Dubdub <span style="font-weight:400">/ Crossword lab</span></div><small>V2 experiment</small></header>
<div class="hero"><h1>How Dubdub learns</h1><p id="label"></p><p>One shared board. Eight answers. The target is <b>five or six solves for each fan.</b></p><div id="simulation" class="notice" hidden>Synthetic dry run · Simulated outcomes for checking the workflow.</div></div>
<section class="card" aria-labelledby="curve-heading">
<div class="row"><div><h2 id="curve-heading">Learning curve</h2><p>Sum of each fan’s distance from 5–6. Lower is better.</p></div>
<div class="switch" id="window" aria-label="Training window"><button type="button" id="view-five" aria-pressed="true">First 5</button><button type="button" id="view-thirty" aria-pressed="false">Through 30</button></div></div>
<div class="legend"><span><i></i><span id="v2-legend">V2 training</span></span><span><i class="v1"></i>V1 historical reference</span></div>
<svg class="plot" id="curve" role="img"></svg>
<p class="stage-note subtle" id="stage-note"></p>
<div class="metrics" id="metrics"></div>
<div class="reference-section">
<small>V1 historical scores</small>
<p class="subtle">The chart aligns round numbers across different dates. Use common frozen dates for a policy comparison.</p>
<div class="reference" id="reference" aria-label="Historical V1 scores"></div>
</div>
</section>
<section class="card" aria-labelledby="rounds-heading"><h2 id="rounds-heading">Inspect a round</h2><p class="subtle">Score order is Sports / Entertainment / Current affairs.</p><div class="rounds" id="rounds"></div></section>
<section class="card" id="selected" aria-label="Selected round"></section>
<section class="card" aria-labelledby="frozen-heading"><h2 id="frozen-heading">Frozen comparisons</h2><p>Shared test dates are the unit of comparison. A day counts as in range when all three fans solve five or six.</p><div id="frozen"></div></section>
<noscript><p>Enable JavaScript to inspect the embedded run and its replays. This report requires no network connection.</p></noscript>
</main>
<script type="application/json" id="report-data">REPORT_PAYLOAD</script>
<script>
"use strict";
const {v2, v1} = JSON.parse(document.querySelector("#report-data").textContent);
const rounds = v2.rounds || [];
const pilot = v2.pilot === true || /\bpilot\b/i.test(v2.label || "");
const fans = [
  ["sports_fan", "Sports"],
  ["entertainment_fan", "Entertainment"],
  ["current_affairs_fan", "Current affairs"]
];
const el = id => document.getElementById(id);
const show = value => {
  if (value == null || value === "") return "—";
  if (Array.isArray(value)) return value.length ? value.map(show).join(" · ") : "None";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
};
const name = key => key.replaceAll("_", " ").replace(/^./, letter => letter.toUpperCase());
const score = scores => Array.isArray(scores) ? scores.join(" / ") : "—";
const gap = scores => Array.isArray(scores) && scores.length === 3 && scores.every(Number.isFinite)
  ? scores.reduce((sum, count) => sum + Math.max(5 - count, 0, count - 6), 0)
  : null;
const edges = values => values == null ? "—" : values.length
  ? values.map(pair => Array.isArray(pair) ? pair.join(" → ") : show(pair)).join(" · ")
  : "None";
let limit = 5;
let current = 0;

function add(parent, tag, value, className) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

function table(parent, columns, rows, caption) {
  const wrap = add(parent, "div", null, "table-wrap");
  wrap.tabIndex = 0;
  wrap.setAttribute("role", "region");
  wrap.setAttribute("aria-label", caption);
  const grid = add(wrap, "table");
  grid.setAttribute("aria-label", caption);
  const labels = add(add(grid, "thead"), "tr");
  for (const column of columns) add(labels, "th", column).scope = "col";
  const body = add(grid, "tbody");
  for (const row of rows) {
    const record = add(body, "tr");
    for (const value of row) {
      const cell = add(record, "td", show(value));
      if (value === "Solved") cell.className = "correct";
      if (value === "Miss") cell.className = "miss";
    }
  }
}

function chart(days) {
  const svg = el("curve");
  svg.replaceChildren();
  const width = Math.max(svg.clientWidth, 260);
  const height = svg.clientHeight || 150;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const old = v1.map(([, scores]) => gap(scores));
  const values = pilot ? [] : days.map(day => gap(day.scores));
  const max = Math.max(4, ...old, ...values);
  const step = Math.ceil(max / 4);
  const ceiling = step * 4;
  const count = pilot ? old.length : limit;
  const left = 27;
  const right = width - 14;
  const bottom = height - 21;
  const x = i => left + i * (right - left) / (count - 1);
  const y = value => bottom - value * (bottom - 10) / ceiling;

  function draw(tag, attributes, content) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (content != null) node.textContent = content;
    svg.append(node);
  }

  svg.setAttribute("aria-label", `Distance from target per training round. Historical V1: ${old.join(", ")}. V2: ${values.length ? values.map(value => value ?? "unrecorded").join(", ") : "no recorded training rounds"}.`);
  for (let value = 0; value <= ceiling; value += step) {
    draw("line", {x1: left, x2: right, y1: y(value), y2: y(value)});
    draw("text", {x: left - 7, y: y(value) + 4, "text-anchor": "end"}, value);
  }
  for (let i = 0; i < count; i++) {
    if (count > 7 && i !== 0 && (i + 1) % 5 !== 0 && i !== count - 1) continue;
    draw("text", {x: x(i), y: height - 2, "text-anchor": "middle"}, `R${i + 1}`);
  }

  function series(points, color, dashed) {
    const path = points.map((value, i) => value == null ? "" :
      `${i === 0 || points[i-1] == null ? "M" : "L"}${x(i)},${y(value)}`).join(" ");
    draw("path", {d: path, stroke: color, "stroke-dasharray": dashed ? "5 4" : "none"});
    points.forEach((value, i) => {
      if (value == null) return;
      draw("circle", {cx: x(i), cy: y(value), r: dashed ? 5 : 3, stroke: color, fill: dashed ? "none" : color});
    });
  }

  series(old, "#a54823", true);
  series(values, "#086853", false);
}

function summary(days) {
  const container = el("metrics");
  container.replaceChildren();
  const gaps = days.map(day => gap(day.scores));
  const first = gaps.indexOf(0);
  const pair = gaps.findIndex((value, i) => value === 0 && gaps[i + 1] === 0);
  const wins = gaps.filter(value => value === 0).length;
  const played = gaps.filter(value => value != null).length;
  const stage = el("stage-note");
  stage.textContent = !days.length ? "No V2 rounds recorded." : pilot
    ? `${days.length} pilot ${days.length === 1 ? "round" : "rounds"} recorded outside the training schedule.`
    : `${days.length} of ${limit} rounds recorded in this view.`;
  container.hidden = pilot || !played;
  const labels = [
    ["First day in range", first < 0 ? "—" : `R${first + 1}`],
    ["First consecutive pair", pair < 0 ? "—" : `R${pair + 1}–R${pair + 2}`],
    ["Days in range", played ? `${wins} / ${played}` : "—"]
  ];
  for (const [label, value] of labels) {
    const metric = add(container, "div");
    add(metric, "strong", value);
    add(metric, "small", label);
  }
}

function entryAudit(parent, entries, plan, trace, memoryTags) {
  if (!entries.size) return;
  const expectedOrder = new Map((plan.order || []).map((id, i) => [id, i + 1]));
  const expectedSolves = plan.solves && new Set(plan.solves);
  const played = new Map((trace || []).map(turn => [turn.word, turn]));
  const group = add(parent, "div", null, "entry-audit");
  group.setAttribute("aria-label", "Entry-level forecast, play, and reading access");
  for (const id of new Set([...(plan.order || []), ...entries.keys(), ...played.keys()])) {
    const entry = entries.get(id);
    const card = add(group, "article");
    add(card, "strong", entry ? `${id} · ${entry.answer}` : id);
    const expectedTurn = expectedOrder.get(id);
    const actual = played.get(id);
    const status = actual?.correct === true ? "Solved" : actual?.action === "pass"
      ? "Pass" : actual?.correct === false ? "Miss" : "Result unrecorded";
    const prediction = expectedSolves ? expectedSolves.has(id) ? "forecast solve" : "forecast miss" : "solve forecast unrecorded";
    add(card, "p", expectedTurn ? `Plan T${expectedTurn} · ${prediction}`
      : plan.order ? "Outside planned order" : "No plan recorded");
    add(card, "p", actual ? `Played T${show(actual.turn)} · ${status}`
      : trace?.length ? "Unattempted in recorded play" : "No play recorded",
      actual?.correct === true ? "correct" : undefined);
    const tag = memoryTags?.[id];
    if (tag) {
      const retained = tag.retained === true ? "Answer in retained memory"
        : tag.retained === false ? "Answer outside retained memory" : "Answer retention unrecorded";
      const source = tag.source_retained === true ? "Source represented"
        : tag.source_retained === false ? "Source outside retained memory" : "Source retention unrecorded";
      add(card, "p", `${show(tag.access)} · ${retained}. ${source}.`, "access");
    }
  }
}

function paths(parent, round) {
  const entries = new Map((round.entries || []).map(entry => [entry.id, entry]));
  const entryName = id => entries.has(id) ? `${id} · ${entries.get(id).answer}` : show(id);
  const list = ids => ids == null ? "—" : ids.length ? ids.map(entryName).join(" → ") : "None";
  fans.forEach(([key, label], i) => {
    const plan = round.plans?.[key] || {};
    const recordedTrace = round.traces?.[key];
    const trace = recordedTrace || [];
    const memory = round.memory?.[key];
    const route = round.routes?.[key];
    const detail = add(parent, "details", null, "trace");
    detail.open = i === 0;
    const expectedIDs = Array.isArray(plan.solves) ? new Set(plan.solves) : null;
    const solvedIDs = [...new Set(trace.filter(turn => turn.correct === true).map(turn => turn.word))];
    add(detail, "summary", `${label} · ${expectedIDs?.size ?? "—"} predicted → ${round.scores?.[i] ?? "—"} solved`);
    if (recordedTrace && expectedIDs) {
      const matched = solvedIDs.filter(id => expectedIDs.has(id));
      add(detail, "p", `${matched.length} of ${expectedIDs.size} predicted solve IDs matched ${solvedIDs.length} recorded solves${matched.length ? ` · ${matched.join(", ")}` : ""}.`);
    }
    if (memory) add(detail, "p", `Memory used ${show(memory.tokens)} of ${show(memory.cap)} tokens.`, "subtle");
    const comparisons = add(detail, "dl", null, "path-grid");
    const actualEdges = trace.flatMap(turn => (turn.donors || []).map(donor => [donor, turn.word]));
    const comparisonsRows = [
      ["Planned order", list(plan.order)],
      ["Actual attempt order", trace.length ? list(trace.map(turn => turn.word)) : "—"],
      ["Predicted solves", list(plan.solves)],
      ["Recorded solves", recordedTrace ? list(solvedIDs) : "—"],
      ["Planned crossings", edges(plan.edges)],
      ["Crossings used", trace.length ? edges(actualEdges) : "—"]
    ];
    for (const [label, value] of comparisonsRows) {
      const column = add(comparisons, "div");
      add(column, "dt", label);
      add(column, "dd", value);
    }
    const entriesPanel = add(detail, "details");
    add(entriesPanel, "summary", "Entry-by-entry forecast, play and reading access");
    entryAudit(entriesPanel, entries, plan, recordedTrace, round.memory_tags?.[key]);
    for (const [key, value] of Object.entries(plan)) {
      if (["order", "edges", "solves"].includes(key)) continue;
      add(detail, "p", `${name(key)} · ${show(value)}`);
    }
    if (route?.missed_solves?.length) {
      add(detail, "p", `Predicted solves missed · ${list(route.missed_solves)}`, "subtle");
    }
    if (route?.unexpected_solves?.length) {
      add(detail, "p", `Unexpected solves · ${list(route.unexpected_solves)}`, "subtle");
    }
    if (route?.edges?.length) {
      table(detail, ["Planned crossing", "Status", "Eliminated a rival"],
        route.edges.map(edge => [`${edge.donor} → ${edge.target}`, name(edge.status),
          edge.rules_out_rival ? "Yes" : "—"]), `${label} planned crossing outcomes`);
    }
    if (trace.length) {
      table(detail, ["Turn", "Entry", "Mask", "Guess", "Result", "Crossings", "Support", "Rival / alternative"],
        trace.map(turn => [turn.turn, entryName(turn.word), turn.mask, turn.guess,
          turn.correct === true ? "Solved" : turn.action === "pass" ? "Pass" : turn.correct === false ? "Miss" : "—",
          turn.donors, turn.support, [
            turn.rival || turn.alternatives,
            ...(turn.visible_letters || []).filter(letter => letter.rules_out_rival)
              .map(letter => `${letter.letter} at position ${letter.position} from ${letter.donor} rules out the rival`)
          ].filter(Boolean).join(" · ")]), `${label} turn replay`);
    } else {
      add(detail, "p", "No turns recorded.");
    }
  });
}

function boardDisplay(parent, round) {
  const board = add(parent, "details");
  add(board, "summary", "Board layout, clues and answers");
  const choice = round.layout_choice;
  if (choice) {
    if (choice.reason) add(board, "p", choice.reason);
    const alternatives = Array.isArray(choice.alternatives) ? choice.alternatives : [];
    if (alternatives.length) {
      table(board, ["Candidate", "Answers"], alternatives.map((answers, i) =>
        [`Board ${i}${i === choice.selected ? " · selected" : ""}`, answers]), "Candidate layouts");
    }
  }
  if (round.layout) {
    const requested = round.layout.requested || {};
    const achieved = round.layout.achieved || {};
    const rows = [...Object.entries(requested).map(([key, value]) => ["Requested", name(key), value]),
      ...Object.entries(achieved).map(([key, value]) => ["Achieved", name(key), value])];
    if (rows.length) table(board, ["Stage", "Characteristic", "Value"], rows, "Requested and achieved layout");
  }
  const display = add(board, "div", null, "board-display");
  if (round.grid?.length && Array.isArray(round.grid) && round.grid.every(row => typeof row === "string" && row.length)) {
    const columns = Math.max(...round.grid.map(row => row.length));
    const grid = add(display, "div", null, "board-grid");
    grid.style.gridTemplateColumns = `repeat(${columns}, minmax(0, 1fr))`;
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", `Solved crossword grid with ${round.grid.length} rows and ${columns} columns`);
    for (const row of round.grid) {
      for (const letter of row.padEnd(columns, "#")) {
        const cell = add(grid, "span", letter === "#" ? "" : letter, letter === "#" ? "cell block" : "cell");
        cell.setAttribute("aria-hidden", "true");
      }
    }
  }
  if (round.entries?.length) {
    table(display, ["Entry", "Answer", "Topic", "Clue", "Depth"],
      round.entries.map(entry => [entry.id, entry.answer, entry.topic, entry.clue, entry.depth]), "Board entries");
  }
}

function inspect(index) {
  current = index;
  const round = rounds[index];
  const panel = el("selected");
  panel.hidden = !round;
  panel.replaceChildren();
  for (const [i, button] of el("rounds").querySelectorAll("button").entries()) {
    button.setAttribute("aria-pressed", String(i === index));
  }
  if (!round) return;
  add(panel, "small", `${pilot ? "Pilot" : "Round"} ${index + 1} · ${show(round.day)}`);
  add(panel, "h2", "Expected and actual solve paths");
  paths(panel, round);

  const review = add(panel, "div", null, "panel-section");
  add(review, "h3", "Reviewer decision and controls");
  const fields = add(review, "dl", null, "review");
  for (const [key, value] of Object.entries(round.review || {})) {
    add(fields, "dt", key === "prediction" ? "Prediction for next round" : name(key));
    add(fields, "dd", show(value));
  }
  const before = round.before || {};
  const after = round.after || {};
  const controls = [...new Set([...Object.keys(before), ...Object.keys(after)])];
  if (controls.length) {
    table(review, ["Control", "Before play", "After review"],
      controls.map(key => [name(key), before[key], after[key]]), "Control values before and after review");
  } else {
    add(review, "p", "No control values recorded.");
  }

  if (round.entries?.length || round.grid?.length || round.layout || round.layout_choice) boardDisplay(panel, round);
}

function setLimit(next) {
  limit = next;
  el("view-five").setAttribute("aria-pressed", String(limit === 5));
  el("view-thirty").setAttribute("aria-pressed", String(limit === 30));
  const days = rounds.slice(0, limit);
  const selector = el("rounds");
  selector.replaceChildren();
  days.forEach((round, i) => {
    const button = add(selector, "button");
    button.type = "button";
    button.setAttribute("aria-controls", "selected");
    add(button, "small", `${pilot ? "Pilot" : "Round"} ${i + 1}`);
    add(button, "strong", score(round.scores));
    add(button, "small", show(round.day));
    button.addEventListener("click", () => inspect(i));
  });
  if (!days.length) add(selector, "p", "No training rounds recorded.");
  inspect(current < days.length ? current : 0);
  chart(days);
  summary(days);
}

function frozen() {
  const tests = v2.tests || [];
  const panel = el("frozen");
  if (!tests.length) {
    add(panel, "p", "No frozen test results recorded.");
    return;
  }
  const days = [...new Set(tests.map(test => test.day))].sort();
  const arms = [...new Set(tests.map(test => test.arm))];
  const byArm = new Map(arms.map(arm => [arm, new Map()]));
  for (const test of tests) {
    const runs = byArm.get(test.arm);
    if (!runs.has(test.day)) runs.set(test.day, []);
    runs.get(test.day).push(test);
  }
  const common = days.filter(day => arms.every(arm => {
    const records = byArm.get(arm).get(day);
    return records?.length === 1 && gap(records[0].scores) != null;
  }));
  table(panel, ["Test date", ...arms], days.map(day => [day, ...arms.map(arm => {
    const matches = byArm.get(arm).get(day);
    return matches?.map(test => {
      const distance = gap(test.scores);
      return `${score(test.scores)}${distance == null ? "" : ` (gap ${distance})`}`;
    }).join(" · ") ?? "—";
  })]), "Scores by frozen arm and date");

  if (common.length && arms.length > 1) {
    add(panel, "p", `Summary across ${common.length} common test ${common.length === 1 ? "date" : "dates"} with one recorded score per arm.`);
    table(panel, ["Policy", "Days in range", "Mean gap"], arms.map(arm => {
      const distances = common.map(day => gap(byArm.get(arm).get(day)[0].scores));
      const wins = distances.filter(distance => distance === 0).length;
      return [arm, `${wins} / ${common.length}`, (distances.reduce((sum, distance) => sum + distance, 0) / common.length).toFixed(2)];
    }), "Frozen arm summary on common dates");
  } else {
    add(panel, "p", "A paired summary requires at least two arms with a valid score on a shared test date.");
  }
}

el("label").textContent = v2.label || "";
if (v2.auditNote) {
  const notice = document.createElement("div");
  notice.className = "notice";
  notice.textContent = v2.auditNote;
  el("label").after(notice);
}
el("simulation").hidden = !v2.simulated;
el("window").hidden = pilot;
el("v2-legend").textContent = pilot ? "V2 training pending" : "V2 training";
v1.forEach(([day, scores], i) => {
  const reference = add(el("reference"), "div");
  reference.setAttribute("aria-label", `V1 round ${i + 1}, ${day}, scores ${score(scores)}`);
  add(reference, "small", `Dec ${day.slice(-2)}`);
  add(reference, "b", scores.join("/"));
});
el("view-five").addEventListener("click", () => setLimit(5));
el("view-thirty").addEventListener("click", () => setLimit(30));
window.addEventListener("resize", () => chart(rounds.slice(0, limit)));
setLimit(5);
frozen();
</script></body></html>"""
