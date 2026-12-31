# Dashboard: node tooltip and side pane

## Intent
Inspect one node of the build graph in place, without scrolling down and matching IDs across tables.

## Goals
- Hover a node: tooltip with name, current stage (Waiting, Tests, Implement, Critique, Done, Parked) and the agents running on it, then round, tests and open finding count. Dependency highlighting stays.
- Before/after steps show Running, not Critique, when in progress, since the records do not say which activity it is; the running agents' names do.
- Click a node: a side pane with everything recorded about it.
- The selected node and the graph scroll position survive the 10 s reload.

Non-goals: no server, no libraries, no new data recorded by `record.py`.

## Layout
- Pane overlays the right side of the window and scrolls on its own; the graph keeps the full width.
- Unit node: stage, round, tests, plan, dependencies, commit, critic verdicts, open findings, agents, timeline entries.
- Before/after step node: status, model, verdict, review rounds, open findings, agents, timeline entries.
- Nothing selected: no pane.
- Close button, Esc, or a click outside the pane and the nodes hides it. Clicking another node switches to it.
- Removed from below: Build units, review cards, After the units, Agents, Open findings.
- Stays below: Retrospective suggestions, Decisions, Waiting on you, full Timeline.

## Approaches
1. Side pane only: room for tables, survives reading; no quick glance.
2. Tooltip only: least work; tables do not fit.
3. **Both (chosen):** quick glance plus full detail.

## How (builder's call unless noted)
- `render.py` renders one hidden detail block per node; the script shows the selected one. Selection is kept in `sessionStorage`.
- Agents are matched by name prefix `"<node> "`, by a `-<node>` suffix, or by stage role (for example `planner`, `design-api`); the clerk is never listed under Other agents; timeline entries by the node ID as a whole word. Agents matching no node (for example a researcher) are listed in an "Other agents" table below the graph, shown only when there are any. Open findings matching no node get an "Other open findings" list the same way.
- Tooltip is the native SVG `<title>`; the page already skips reload while a node is hovered.
- Tests go in `test_record.py`.
