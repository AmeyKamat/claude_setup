import html
import json
import os
import sys

HERE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
STATE = os.path.join(HERE, "state.json")
OUT = os.path.join(HERE, "dashboard.html")

CRITIC_LABELS = {"functionality": "Functionality", "security": "Security", "api_design": "API design", "code_quality": "Code quality"}


def esc(value):
    return html.escape(str(value), quote=True)


def verdict_cell(value):
    cls = {"happy": "ok", "changes wanted": "warn"}.get(value, "muted")
    return f'<span class="pill {cls}">{esc(value)}</span>'


def reviewers(units):
    return list(dict.fromkeys(key for u in units for key in u.get("critics", {})))


def unit_rows(units, names):
    rows = []
    for u in units:
        tests = u.get("tests", {})
        critics = u.get("critics", {})
        cells = "".join(f"<td>{verdict_cell(critics[c]) if c in critics else ''}</td>" for c in names)
        rows.append(
            "<tr>"
            f"<td>{esc(u.get('id'))}</td>"
            f"<td>{esc(u.get('name'))}<div class=\"sub\">{esc(u.get('plan', ''))}</div></td>"
            f"<td>{esc(u.get('stage'))}</td>"
            f"<td>{esc(u.get('round'))}</td>"
            f"<td><span class=\"ok-text\">{esc(tests.get('pass', 0))} pass</span> / <span class=\"bad-text\">{esc(tests.get('fail', 0))} fail</span></td>"
            f"{cells}"
            "</tr>"
        )
    return "\n".join(rows)


def aspects(step):
    return {name.split("-", 1)[-1]: value for name, value in step.get("critics", {}).items()}


def round_rows(history, names):
    rows = []
    for entry in history:
        critics = aspects(entry)
        cells = "".join(f"<td>{verdict_cell(critics[n]) if n in critics else ''}</td>" for n in names)
        rows.append(f"<tr><td>{esc(entry.get('round', ''))}</td>{cells}</tr>")
    return "".join(rows)


def stage_card(step):
    history = step.get("history") or ([step] if step.get("critics") else [])
    names = list(dict.fromkeys(n for entry in history for n in aspects(entry)))
    title = f"{esc(step.get('name'))} review"
    headers = "".join(f"<th>{esc(n)}</th>" for n in names)
    table = f"<table><thead><tr><th>Round</th>{headers}</tr></thead><tbody>{round_rows(history, names)}</tbody></table>"
    body = table if history else '<div class="muted">No reviews yet</div>'
    return f'<div class="card wide"><h2>{title}</h2><div class="sub">{esc(step.get("status"))}</div>{body}</div>'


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


def agent_rows(agents):
    if not agents:
        return "<tr><td colspan=\"5\" class=\"muted\">No agents yet</td></tr>"
    ordered = sorted(agents, key=lambda a: a.get("status") != "running")
    return "\n".join(
        "<tr>" + "".join(f"<td>{esc(a.get(key, ''))}</td>" for key in ("agent", "model", "task", "status", "tokens")) + "</tr>"
        for a in ordered
    )


def after_rows(steps):
    return "\n".join(
        f"<tr><td>{esc(s.get('name'))}</td><td>{esc(s.get('model'))}</td><td>{esc(s.get('status'))}</td><td>{esc(s.get('result', ''))}</td></tr>"
        for s in steps
    )


def suggestion_table(suggestions):
    if not suggestions:
        return '<div class="muted">No suggestions yet</div>'
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(s.get(key, ''))}</td>" for key in ("target", "text", "evidence", "status")) + "</tr>"
        for s in suggestions
    )
    return f"<table><thead><tr><th>Target</th><th>Suggestion</th><th>Evidence</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>"


def finding_items(findings):
    if not findings:
        return "<li class=\"muted\">No open findings</li>"
    return "\n".join(
        f"<li><span class=\"pill muted\">{esc(f.get('critic', ''))}</span> {esc(f.get('unit', ''))}: {esc(f.get('text', ''))}</li>"
        for f in findings
    )


CSS = """
:root { color-scheme: light dark; --bg:#f6f7f9; --card:#ffffff; --text:#1d2330; --muted:#6b7280; --line:#e2e5ea; --ok:#15803d; --warn:#b45309; --bad:#b91c1c; --okbg:#dcfce7; --warnbg:#fef3c7; --mutedbg:#eceff3; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#14171c; --card:#1e232b; --text:#e7eaf0; --muted:#9aa3b2; --line:#2c333d; --ok:#4ade80; --warn:#fbbf24; --bad:#f87171; --okbg:#14532d; --warnbg:#78350f; --mutedbg:#2c333d; }
}
* { box-sizing: border-box; }
body { margin: 0; padding: 24px; background: var(--bg); color: var(--text); font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
h1 { margin: 0 0 4px; font-size: 22px; }
h2 { margin: 0 0 10px; font-size: 16px; }
.header { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
.phase { font-size: 16px; font-weight: 600; }
.muted { color: var(--muted); }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 16px; overflow-x: auto; }
.wide { grid-column: 1 / -1; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); }
.sub { font-size: 12px; color: var(--muted); }
.pill { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; background: var(--mutedbg); color: var(--muted); }
.pill.ok { background: var(--okbg); color: var(--ok); }
.pill.warn { background: var(--warnbg); color: var(--warn); }
.ok-text { color: var(--ok); }
.bad-text { color: var(--bad); }
ul { margin: 0; padding-left: 18px; }
li { margin: 4px 0; }
.time { font-family: ui-monospace, Menlo, monospace; font-size: 12px; color: var(--muted); margin-right: 6px; }
.edge { fill: none; stroke: var(--muted); stroke-width: 1.5; }
.node rect { fill: var(--mutedbg); stroke: var(--line); }
.node text { fill: var(--text); font-size: 13px; }
.node text.stage { fill: var(--muted); font-size: 11px; }
.n-run rect { fill: var(--warnbg); stroke: var(--warn); }
.n-done rect { fill: var(--okbg); stroke: var(--ok); }
.n-parked rect { stroke: var(--bad); stroke-width: 2; }
"""


STAGE_CLASS = {"Done": "n-done", "Parked": "n-parked", "Tests": "n-run", "Implement": "n-run", "Critique": "n-run"}


def step_nodes(steps, previous):
    nodes = []
    for step in steps:
        name = step.get("name", "")
        stage = {"done": "Done", "running": "Critique", "parked": "Parked"}.get(step.get("status"), "Waiting")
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


def dag_svg(state):
    nodes = graph_nodes(state)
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
            edges.append(f'<path class="edge" d="M{x0} {y0} C{x0 + 30} {y0} {x - 30} {y + 24} {x} {y + 24}"/>')
        label = name if key == name else f"{key} {name}"
        short = label if len(label) <= 28 else label[:27] + "\u2026"
        boxes.append(
            f'<g class="node {STAGE_CLASS.get(stage, "n-wait")}"><title>{esc(label)}</title>'
            f'<rect x="{x}" y="{y}" width="200" height="48" rx="8"/>'
            f'<text x="{x + 10}" y="{y + 20}">{esc(short)}</text>'
            f'<text class="stage" x="{x + 10}" y="{y + 38}">{esc(stage)}</text></g>'
        )
    width = 20 + (max(depth.values(), default=0) + 1) * 250
    height = 20 + max(rows.values(), default=0) * 64
    return f'<svg width="{width}" height="{height}" role="img" aria-label="Build graph">{"".join(edges)}{"".join(boxes)}</svg>'


def render(state):
    units = state.get("units", [])
    names = reviewers(units)
    headers = "".join(f"<th>{esc(CRITIC_LABELS.get(n, n.replace('_', ' ')))}</th>" for n in names)
    stage_cards = "\n".join(stage_card(step) for step in state.get("before_units", []))
    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="10">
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
{stage_cards}
  <div class="card wide">
    <h2>Build units</h2>
    <table>
      <thead><tr><th>ID</th><th>Unit</th><th>Stage</th><th>Round</th><th>Tests</th>{headers}</tr></thead>
      <tbody>
{unit_rows(units, names)}
      </tbody>
    </table>
  </div>
  <div class="card wide">
    <h2>Agents</h2>
    <table>
      <thead><tr><th>Agent</th><th>Model</th><th>Task</th><th>Status</th><th>Tokens</th></tr></thead>
      <tbody>
{agent_rows(state.get('agents', []))}
      </tbody>
    </table>
  </div>
  <div class="card">
    <h2>After the units</h2>
    <table>
      <thead><tr><th>Step</th><th>Model</th><th>Status</th><th>Verdict</th></tr></thead>
      <tbody>
{after_rows(state.get('after_units', []))}
      </tbody>
    </table>
  </div>
  <div class="card wide">
    <h2>Retrospective suggestions</h2>
    {suggestion_table(state.get('suggestions', []))}
  </div>
  <div class="card">
    <h2>Open findings</h2>
    <ul>
{finding_items(state.get('findings', []))}
    </ul>
  </div>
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
  <div class="card wide">
    <h2>Timeline</h2>
    <ul>
{timeline_items(state.get('timeline', []))}
    </ul>
  </div>
</div>
</body>
</html>
"""
    return body


def main():
    with open(STATE, encoding="utf-8") as f:
        state = json.load(f)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(state))
    print(OUT)


if __name__ == "__main__":
    main()
