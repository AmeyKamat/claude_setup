import html
import json
import os
import re
import sys

HERE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
STATE = os.path.join(HERE, "state.json")
OUT = os.path.join(HERE, "dashboard.html")

STAGE_AGENTS = {
    "spec": ("spec-", "product-manager"),
    "design": ("design-", "system-designer"),
    "ui design": ("ui-",),
    "plan": ("plan-", "planner"),
    "holistic": ("final holistic",),
    "retrospective": ("final retrospective",),
}

CRITIC_LABELS = {"functionality": "Functionality", "security": "Security", "api_design": "API design", "code_quality": "Code quality"}


def esc(value):
    return html.escape(str(value), quote=True)


def verdict_cell(value):
    cls = {"happy": "ok", "changes wanted": "warn"}.get(value, "muted")
    return f'<span class="pill {cls}">{esc(value)}</span>'


def aspects(step):
    return {name.split("-", 1)[-1]: value for name, value in step.get("critics", {}).items()}


def round_rows(history, names):
    rows = []
    for entry in history:
        critics = aspects(entry)
        cells = "".join(f"<td>{verdict_cell(critics[n]) if n in critics else ''}</td>" for n in names)
        rows.append(f"<tr><td>{esc(entry.get('round', ''))}</td>{cells}</tr>")
    return "".join(rows)


def table(headers, rows):
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"


def label(critic):
    return CRITIC_LABELS.get(critic, critic.replace("_", " "))


def list_items(items, empty):
    if not items:
        return f"<li class=\"muted\">{esc(empty)}</li>"
    return "\n".join(f"<li>{esc(i)}</li>" for i in items)


def timeline_items(entries):
    if not entries:
        return "<li class=\"muted\">No events yet</li>"
    ordered = sorted(entries, key=lambda e: e.get("time", ""), reverse=True)
    return "\n".join(
        f"<li><span class=\"time\">{esc(e.get('time', ''))}</span> {esc(e.get('event', ''))}</li>"
        for e in ordered
    )


def agent_table(agents):
    ordered = sorted(agents, key=lambda a: a.get("status") != "running")
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(a.get(key, ''))}</td>" for key in ("agent", "model", "task", "status", "tokens")) + "</tr>"
        for a in ordered
    )
    return table(("Agent", "Model", "Task", "Status", "Tokens"), rows)


def suggestion_table(suggestions):
    if not suggestions:
        return '<div class="muted">No suggestions yet</div>'
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(s.get(key, ''))}</td>" for key in ("target", "text", "evidence", "status")) + "</tr>"
        for s in suggestions
    )
    return f"<table><thead><tr><th>Target</th><th>Suggestion</th><th>Evidence</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>"


def finding_items(findings):
    return "\n".join(
        f"<li><span class=\"pill muted\">{esc(f.get('critic', ''))}</span> {esc(f.get('unit', ''))}: {esc(f.get('text', ''))}</li>"
        for f in findings
    )


CSS = """
:root { color-scheme: light dark; --bg:#e9edf8; --glow1:rgba(99,102,241,.30); --glow2:rgba(20,184,166,.26); --card:#ffffff; --glass:rgba(255,255,255,.62); --rim:#d5daec; --nodebg:#eef0f8; --runbg:#ffe9b8; --donebg:#cdf3e2; --text:#0d1326; --muted:#465070; --line:rgba(30,41,90,.14); --ok:#056644; --warn:#8a4b00; --bad:#b0123b; --okbg:rgba(16,185,129,.18); --warnbg:rgba(245,158,11,.22); --mutedbg:rgba(71,85,135,.10); --shadow:0 10px 30px rgba(40,50,100,.14); }
@media (prefers-color-scheme: dark) {
  :root { --bg:#080b18; --glow1:rgba(99,102,241,.38); --glow2:rgba(20,184,166,.24); --card:#141a30; --glass:rgba(24,31,58,.62); --rim:#2b3356; --nodebg:#232b48; --runbg:#4a3508; --donebg:#0c3d30; --text:#f4f6ff; --muted:#b4bcda; --line:rgba(255,255,255,.11); --ok:#5ff0b4; --warn:#ffc861; --bad:#ff8aa5; --okbg:rgba(52,211,153,.17); --warnbg:rgba(251,191,36,.18); --mutedbg:rgba(255,255,255,.08); --shadow:0 14px 40px rgba(0,0,0,.45); }
}
* { box-sizing: border-box; }
body { margin: 0; padding: 28px; min-height: 100vh; color: var(--text); font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-variant-numeric: tabular-nums; background: radial-gradient(60vw 50vh at 8% 0%, var(--glow1), transparent 70%), radial-gradient(55vw 60vh at 100% 35%, var(--glow2), transparent 70%), var(--bg); background-attachment: fixed; }
h1 { margin: 0 0 6px; font-size: 30px; font-weight: 700; letter-spacing: -.02em; }
h2 { margin: 0 0 12px; font-size: 16px; font-weight: 650; }
.header { display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: 8px; margin-bottom: 22px; }
.phase { display: inline-block; padding: 3px 12px; border-radius: 999px; background: var(--card); border: 1px solid var(--rim); font-size: 14px; font-weight: 600; }
.muted { color: var(--muted); }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; }
.card { background: var(--card); border: 1px solid var(--rim); border-radius: 18px; padding: 20px; overflow-x: auto; box-shadow: var(--shadow); }
.wide { grid-column: 1 / -1; }
.halves { grid-column: 1 / -1; display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-size: 13px; font-weight: 600; color: var(--muted); }
.sub { font-size: 12px; color: var(--muted); }
.pill { display: inline-block; padding: 2px 9px; border-radius: 9px; font-size: 12px; font-weight: 600; background: var(--mutedbg); color: var(--muted); }
.pill.ok { background: var(--okbg); color: var(--ok); }
.pill.warn { background: var(--warnbg); color: var(--warn); }
.ok-text { color: var(--ok); }
.bad-text { color: var(--bad); }
ul { margin: 0; padding-left: 18px; }
li { margin: 5px 0; }
.time { font-family: ui-monospace, Menlo, monospace; font-size: 12px; color: var(--muted); margin-right: 8px; }
.edge { fill: none; stroke: var(--muted); stroke-width: 1.5; opacity: .6; }
.node rect { fill: var(--nodebg); stroke: var(--line); stroke-width: 1.5; }
.node text { fill: var(--text); font-size: 13px; font-weight: 600; }
.node text.stage { fill: var(--muted); font-size: 11px; font-weight: 500; }
.n-run rect { fill: var(--runbg); stroke: var(--warn); filter: drop-shadow(0 0 7px var(--warn)); }
.n-done rect { fill: var(--donebg); stroke: var(--ok); }
.n-parked rect { stroke: var(--bad); stroke-width: 2.5; }
.node { cursor: pointer; }
.node.selected rect { stroke: var(--text); stroke-width: 2.5; }
#pane { position: fixed; top: 16px; right: 16px; bottom: 16px; width: var(--pane-width, 440px); max-width: calc(100% - 32px); overflow-y: auto; background: var(--glass); -webkit-backdrop-filter: blur(22px) saturate(160%); backdrop-filter: blur(22px) saturate(160%); }
#grip { position: fixed; top: 40px; bottom: 40px; right: calc(min(var(--pane-width, 440px), 100% - 32px) + 10px); width: 12px; cursor: ew-resize; touch-action: none; z-index: 1; }
#grip::after { content: ""; position: absolute; top: calc(50% - 24px); left: 4px; width: 4px; height: 48px; border-radius: 4px; background: var(--muted); }
#grip:focus-visible { outline: 2px solid var(--text); border-radius: 6px; }
#pane[hidden] + #grip { display: none; }
#close { float: right; background: none; border: 0; color: var(--muted); font-size: 16px; cursor: pointer; }
#close:focus-visible { outline: 2px solid var(--text); border-radius: 6px; }
dl { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; }
dt { color: var(--muted); }
dd { margin: 0; }
h3 { margin: 18px 0 6px; font-size: 13px; }
svg.tracing .node:not(.lit), svg.tracing .edge:not(.lit) { opacity: .2; }
svg.tracing .edge.lit { stroke: var(--text); stroke-width: 2.5; opacity: 1; }
svg.tracing .node.lit rect { stroke: var(--text); stroke-width: 2; }
@media (max-width: 720px) { body { padding: 14px; } .grid { grid-template-columns: 1fr; } .halves { grid-template-columns: 1fr; } }
"""


SCRIPT = """
const graph = document.querySelector("svg");
const nodes = [...graph.querySelectorAll(".node")];
const edges = [...graph.querySelectorAll(".edge")];

function reach(start, near, far) {
  const found = new Set([start]);
  for (const id of found) {
    edges.filter(e => e.dataset[near] === id).forEach(e => found.add(e.dataset[far]));
  }
  return found;
}

function trace(id) {
  const up = reach(id, "to", "from");
  const down = reach(id, "from", "to");
  nodes.forEach(n => n.classList.toggle("lit", up.has(n.dataset.id) || down.has(n.dataset.id)));
  edges.forEach(e => e.classList.toggle("lit", up.has(e.dataset.to) || down.has(e.dataset.from)));
  graph.classList.add("tracing");
}

nodes.forEach(n => {
  n.addEventListener("mouseover", () => trace(n.dataset.id));
  n.addEventListener("mouseout", () => graph.classList.remove("tracing"));
});

const pane = document.getElementById("pane");

function select(id) {
  let found = false;
  pane.querySelectorAll(".detail").forEach(d => {
    d.hidden = d.dataset.id !== id;
    found = found || !d.hidden;
  });
  pane.hidden = !found;
  nodes.forEach(n => n.classList.toggle("selected", n.dataset.id === id));
  sessionStorage.setItem("node", found ? id : "");
}

nodes.forEach(n => n.addEventListener("click", () => {
  select(n.dataset.id);
  pane.scrollTop = 0;
}));
document.getElementById("close").addEventListener("click", () => select(""));
document.addEventListener("click", e => {
  if (!e.target.closest("#pane, #grip, .node")) select("");
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape") select("");
});
select(sessionStorage.getItem("node"));
pane.scrollTop = sessionStorage.getItem("paneScroll");
addEventListener("pagehide", () => sessionStorage.setItem("paneScroll", pane.scrollTop));

const grip = document.getElementById("grip");
let resizing = false;

function setWidth(width) {
  const fitted = Math.round(Math.max(320, Math.min(width, innerWidth - 32)));
  document.documentElement.style.setProperty("--pane-width", fitted + "px");
  sessionStorage.setItem("paneWidth", fitted);
}

grip.addEventListener("pointerdown", e => {
  resizing = true;
  grip.setPointerCapture(e.pointerId);
  e.preventDefault();
});
grip.addEventListener("pointermove", e => {
  if (resizing) setWidth(document.documentElement.clientWidth - e.clientX - 16);
});
grip.addEventListener("lostpointercapture", () => resizing = false);
grip.addEventListener("keydown", e => {
  const step = { ArrowLeft: 40, ArrowRight: -40 }[e.key];
  if (!step) return;
  e.preventDefault();
  setWidth(pane.offsetWidth + step);
});
if (sessionStorage.getItem("paneWidth")) setWidth(Number(sessionStorage.getItem("paneWidth")));

const scroller = graph.parentElement;
scroller.scrollLeft = sessionStorage.getItem("graphScroll");
addEventListener("pagehide", () => sessionStorage.setItem("graphScroll", scroller.scrollLeft));

setInterval(() => {
  if (!graph.classList.contains("tracing") && !resizing) location.reload();
}, 10000);
"""


STAGE_CLASS = {"Running": "n-run", "Done": "n-done", "Parked": "n-parked", "Tests": "n-run", "Implement": "n-run", "Critique": "n-run"}


def step_nodes(steps, previous):
    nodes = []
    for step in steps:
        name = step.get("name", "")
        stage = {"done": "Done", "running": "Running", "parked": "Parked"}.get(step.get("status"), "Waiting")
        nodes.append((name, name, stage, previous))
        previous = [name]
    return nodes


def graph_nodes(state):
    units = state.get("units", [])
    before = step_nodes(state.get("before_units", []), [])
    start = [before[-1][0]] if before else []
    nodes = [(u.get("id"), u.get("name", ""), u.get("stage", "Waiting"), u.get("deps") or start) for u in units]
    ends = [u.get("id") for u in units] or start
    return before + nodes + step_nodes(state.get("after_units", []), ends)


def levels(nodes):
    deps = {n[0]: n[3] for n in nodes}
    found = {}

    def level(key, seen):
        if key in found:
            return found[key]
        before = [level(d, seen | {key}) for d in deps[key] if d in deps and d not in seen]
        found[key] = 1 + max(before, default=-1)
        return found[key]

    for key in deps:
        level(key, set())
    return found


def records_by_node(state):
    return {s.get("name", ""): s for s in state.get("before_units", []) + state.get("after_units", [])} | {
        u.get("id"): u for u in state.get("units", [])
    }


def agents_for(state, key):
    node = re.escape(key.casefold())
    prefixes = (f"{key.casefold()} ", *STAGE_AGENTS.get(key.casefold(), ()))
    suffixed = re.compile(rf"-{node}(?![\w])")

    def belongs(name):
        return name.startswith(prefixes) or bool(suffixed.search(name))

    return [a for a in state.get("agents", []) if belongs(a.get("agent", "").casefold())]


def findings_for(state, key):
    return [f for f in state.get("findings", []) if f.get("unit", "").casefold() == key.casefold()]


def events_for(state, key):
    word = re.compile(rf"(?<![\w-]){re.escape(key)}(?![\w-])", re.IGNORECASE)
    return [e for e in state.get("timeline", []) if word.search(e.get("event", ""))]


def tooltip(state, key, title, stage, record):
    lines = [title, stage + (f" \u00b7 round {record['round']}" if record.get("round") else "")]
    running = [a["agent"] for a in agents_for(state, key) if a.get("status") == "running"]
    if running:
        lines.append(f"Running: {', '.join(running)}")
    facts = []
    if "tests" in record:
        facts.append(f"Tests: {record['tests'].get('pass', 0)} pass, {record['tests'].get('fail', 0)} fail")
    count = len(findings_for(state, key))
    if count:
        facts.append(f"{count} open finding{'s' if count > 1 else ''}")
    if facts:
        lines.append(" \u00b7 ".join(facts))
    return "\n".join(lines)


def fields(stage, deps, record):
    tests = record.get("tests")
    pairs = (
        ("Stage", stage),
        ("Round", record.get("round")),
        ("Model", record.get("model")),
        ("Tests", f"{tests.get('pass', 0)} pass / {tests.get('fail', 0)} fail" if tests else None),
        ("Verdict", record.get("result")),
        ("Plan", record.get("plan")),
        ("Depends on", ", ".join(deps)),
        ("Commit", record.get("commit")),
    )
    return "<dl>" + "".join(f"<dt>{name}</dt><dd>{esc(value)}</dd>" for name, value in pairs if value) + "</dl>"


def critic_tables(record):
    current = record.get("critics", {})
    history = record.get("history", [])
    parts = []
    if current:
        rows = "".join(f"<tr><td>{esc(label(c))}</td><td>{verdict_cell(v)}</td></tr>" for c, v in aspects(record).items())
        parts.append("<h3>Critics</h3>" + table(("Critic", "Verdict"), rows))
    if history:
        names = list(dict.fromkeys(n for entry in history for n in aspects(entry)))
        headers = ["Round"] + [label(n) for n in names]
        parts.append("<h3>Review rounds</h3>" + table(headers, round_rows(history, names)))
    return "".join(parts)


def node_detail(state, key, title, stage, deps, record):
    parts = [f"<h2>{esc(title)}</h2>", fields(stage, deps, record), critic_tables(record)]
    findings = findings_for(state, key)
    if findings:
        parts.append(f"<h3>Open findings</h3><ul>{finding_items(findings)}</ul>")
    agents = agents_for(state, key)
    if agents:
        parts.append("<h3>Agents</h3>" + agent_table(agents))
    events = events_for(state, key)
    if events:
        parts.append(f"<h3>Timeline</h3><ul>{timeline_items(events)}</ul>")
    return f'<section class="detail" data-id="{esc(key)}" hidden>{"".join(parts)}</section>'


def node_title(key, name):
    return name if key == name else f"{key} {name}"


def node_details(state):
    records = records_by_node(state)
    return "".join(
        node_detail(state, key, node_title(key, name), stage, deps, records.get(key, {}))
        for key, name, stage, deps in graph_nodes(state)
    )


def other_cards(state):
    keys = [n[0] for n in graph_nodes(state)]
    agents = [
        a for a in state.get("agents", [])
        if a.get("agent") != "clerk" and not any(a in agents_for(state, k) for k in keys)
    ]
    findings = [f for f in state.get("findings", []) if not any(f in findings_for(state, k) for k in keys)]
    cards = []
    if agents:
        cards.append(f'<div class="card wide"><h2>Other agents</h2>{agent_table(agents)}</div>')
    if findings:
        cards.append(f'<div class="card wide"><h2>Other open findings</h2><ul>{finding_items(findings)}</ul></div>')
    return "".join(cards)


def dag_svg(state):
    nodes = graph_nodes(state)
    records = records_by_node(state)
    depth = levels(nodes)
    rows, place = {}, {}
    for key, _, _, _ in nodes:
        row = rows.get(depth[key], 0)
        rows[depth[key]] = row + 1
        place[key] = (10 + depth[key] * 250, 10 + row * 64)
    edges, boxes = [], []
    for key, name, stage, deps in nodes:
        x, y = place[key]
        for dep in deps:
            if dep not in place:
                continue
            x0, y0 = place[dep][0] + 200, place[dep][1] + 24
            edges.append(f'<path class="edge" data-from="{esc(dep)}" data-to="{esc(key)}" d="M{x0} {y0} C{x0 + 30} {y0} {x - 30} {y + 24} {x} {y + 24}"/>')
        title = node_title(key, name)
        short = title if len(title) <= 28 else title[:27] + "\u2026"
        tip = tooltip(state, key, title, stage, records.get(key, {}))
        boxes.append(
            f'<g class="node {STAGE_CLASS.get(stage, "n-wait")}" data-id="{esc(key)}"><title>{esc(tip)}</title>'
            f'<rect x="{x}" y="{y}" width="200" height="48" rx="8"/>'
            f'<text x="{x + 10}" y="{y + 20}">{esc(short)}</text>'
            f'<text class="stage" x="{x + 10}" y="{y + 38}">{esc(stage)}</text></g>'
        )
    width = 20 + (max(depth.values(), default=0) + 1) * 250
    height = 20 + max(rows.values(), default=0) * 64
    return f'<svg width="{width}" height="{height}" role="img" aria-label="Build graph">{"".join(edges)}{"".join(boxes)}</svg>'


def render(state):
    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(state.get("title", "Build loop"))}</title>
<style>{CSS}</style>
</head>
<body>
<div class="header">
  <div>
    <h1>{esc(state.get("title", "Build loop"))}</h1>
    <div class="phase">{esc(state.get('phase', ''))}</div>
  </div>
  <div class="muted">Last updated: {esc(state.get('updated', ''))}</div>
</div>
<div class="grid">
  <div class="card wide">
    <h2>Build graph</h2>
    {dag_svg(state)}
  </div>
  {other_cards(state)}
  <div class="card wide">
    <h2>Retrospective suggestions</h2>
    {suggestion_table(state.get('suggestions', []))}
  </div>
  <div class="halves">
  <div class="card">
    <h2>Decisions made</h2>
    <ul>
{list_items(state.get('decisions', []), 'No decisions yet')}
    </ul>
  </div>
  <div class="card">
    <h2>Waiting on you</h2>
    <ul>
{list_items(state.get('waiting_on_you', []), 'Nothing waiting')}
    </ul>
  </div>
  </div>
  <div class="card wide">
    <h2>Timeline</h2>
    <ul>
{timeline_items(state.get('timeline', []))}
    </ul>
  </div>
</div>
<aside id="pane" class="card" hidden>
  <button id="close" aria-label="Close">\u2715</button>
  {node_details(state)}
</aside>
<div id="grip" role="separator" aria-orientation="vertical" aria-label="Resize side pane" tabindex="0"></div>
<script>{SCRIPT}</script>
</body>
</html>
"""
    return body


def main():
    with open(STATE, encoding="utf-8") as f:
        state = json.load(f)
    with open(OUT + ".tmp", "w", encoding="utf-8") as f:
        f.write(render(state))
    os.replace(OUT + ".tmp", OUT)
    print(OUT)


if __name__ == "__main__":
    main()
