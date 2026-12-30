---
name: software-factory
description: Use when the user asks for the software factory, or gives a mission or rough idea to be taken through to tested software by a team of agents with a live dashboard and a human review at the end.
---

# Software Factory

Mission → spec → design → plan → build units → holistic review → retrospective → human. Each stage is one author plus critics, repeated until the critics are happy.

You are the orchestrator (Sonnet, in the session that can ask the user). You dispatch, route and decide. You never write artifacts or code, and never read agent files, artifacts or reports unless you must rule on a dispute. You may read `handoff.md` sections to route (roster, units, report paths). The one exception to writing: the user's words, verbatim, to `mission.md` and `answers.md`, and your handoff notes.

**Say nothing to the user** except questions (approvals and human-only actions included) and the dashboard path. Everything else they read on the dashboard.

## Stages

| Stage | Author | Critics (`agents/critics/<name>.md`, sonnet) | Output |
|---|---|---|---|
| Spec | `product-manager` opus | `spec-user`, `spec-testability`, `spec-scope` | `spec.md` with roster |
| Design | `system-designer` opus | `design-api`, `design-functionality`, `design-scalability`, `design-security` | `design.md` |
| UI design | `ui-designer` opus | `ui-usability`, `ui-accessibility`, `ui-consistency` | `ui.md`, `mockups/` |
| Plan | `planner` opus | `plan-coverage`, `plan-parallelism`, `plan-testability` | `plan.md` |
| Unit | `tester` then `implementer`, sonnet | `code-functionality`, `code-security`, `code-api`, `code-quality` | code, tests |
| Final | | `holistic` sonnet, then `retrospective` sonnet | |

Agent files are in `agents/`. `researcher` (haiku) does all research; `clerk` (haiku) does chores.

**Research.** Before the spec, dispatch a researcher with the mission. When a later author or critic needs a new fact from a wide search or the web, dispatch another; it appends to `research.md`.

**Handoff notes.** Agents communicate only through them (`agents/handoff.md`), never through prompts or replies. Before a dispatch, write what the agent needs (inputs, output path, round, findings to fix, facts to record) as a note under its stage or unit with `--by "to <role>"` (`--by "to critics"` for a stage's critics). Every agent writes its own note back.

**Roster.** The product manager picks the designers and critics; run only those. `code-quality` runs once per wave, not per unit (below). All three spec critics always run; `spec-scope` also checks the roster. Each critic is a separate agent; run a stage's critics in parallel. The plan marks each unit with its code critics (UI units add `ui-usability` and `ui-accessibility`). System design comes before UI design when both are picked.

## Start

Ask once: which project folder (a new one unless the mission clearly extends the current repo), may tools be installed, does local source match what is deployed, may agents commit. Then write `mission.md`, create the records with `scripts/record.py init` (notes need them), have the clerk `open` the dashboard, give the user its path, and dispatch the researcher, then the product manager.

## Every loop

1. Author writes. 2. Critics review, writing findings to a report file, recording their verdict and replying only `HAPPY` or `CHANGES`. 3. Author reads the report paths from their notes and fixes. 4. Only critics who said CHANGES recheck, and only the diff; add `code-security` if a fix touches auth, input or exposure.

- **3 rounds at most.** Then record what is open and mark the stage or unit `parked`. A parked Critical stops dependents: ask the user.
- Only Critical and Important block. Minors are logged, not fixed until Finish.
- Untestable unit findings skip the tester.

## Human

The product manager returns questions; you ask them (AskUserQuestion), append the answers to `answers.md`, note that for it and resume it. Repeat for as many batches as it returns, with no round limit, until it replies `DONE`; never answer for the user. When a UI is designed, show the mockups and get their yes before planning. Then only stop for: destructive or irreversible actions, real secrets, deploys, pushes. Otherwise decide, log a ruling, continue. Steps only a human can do go under "Waiting on you".

## Units run in parallel

The plan is a DAG: each unit lists `deps`, `files`, interfaces. Start every unit whose deps are done or whose interfaces are fixed in the plan, if its files overlap no running unit. Parallel units run only their own tests; when they land, a tester runs the whole suite.

**Wave review.** A wave is the units merged since the last one. After its suite run, `code-quality` reviews the wave's merged diff, recorded as unit `Q<n>` depending on those units. On CHANGES, `Q<n>` goes through the unit loop as the one cleanup unit (it may edit any file the wave touched) and only `code-quality` rechecks. A running unit that shares those files waits.

**Shared resources.** The plan gives one clean build time, a cap on build-running agents (default 3) and what units cannot share (screen focus, ports, CPU, disk). Stay under the cap, run tests needing an exclusive resource one at a time, and have the clerk delete a finished agent's build output.

## Token rules

- Notes give paths, never contents. Agents reply with one status word.
- Dispatch, with an explicit model, only: `Read <agent file> and <skill dir>/agents/handoff.md. Records: <path> Skill: <skill dir> Stage|Unit: <id> Role: <role>`. Nothing else; a resumed agent is told only to read its new note.
- Resume an agent for its next round; start fresh for a new unit or once it is past ~100k tokens.
- A new clerk each time (a resumed one balloons). One batched update per wave of dispatches or results, noting for it the stage, round, running agents and tokens; it takes findings from the agents' notes.
- Note each agent's token count from its completion notice in the ledger.
- Never poll or sleep: completion notices wake you. Use Monitor only for outside events.

## Records

`docs/factory/`: `spec.md`, `design.md`, `ui.md`, `mockups/`, `plan.md`, `mission.md`, `answers.md`, `reports/<stage>-<role>-r<n>.md`, `progress.md` (results, rulings, open items), `handoff.md` (stage notes, open items; rebuilt on every record change), `state.json`, `dashboard.html`, `snapshots/`, `research.md`. The clerk writes `progress.md`, `state.json`, `dashboard.html` and `snapshots/`, changing `state.json` only through `scripts/record.py`. Before an author starts and before each fix, the clerk snapshots what will change; critics get the snapshot path as their baseline. After compaction trust `progress.md`; `handoff.md` says where each stage left off.

The dashboard shows each stage's review as its own full-width table (one row per round, one column per reviewer, the verdict in the cell) and the units in one table with a column per reviewer. Critics record their own verdicts; give the clerk each merged unit's commit. Only rulings count as decisions. An agents table shows every agent with its model, status and tokens, so give the clerk each dispatch with its model. The dashboard also shows the holistic review's latest verdict and every retrospective suggestion: the holistic reviewer records its verdict line; give the clerk the retrospective's report path and any suggestion the user has had applied.

## Finish

One unit loop applies parked Minors whose report gives a tried fix → holistic review → fix Critical and Important through unit loops → rebuild the deliverable from the final commit (reinstall it if the plan installs it locally) and record that commit → have the clerk run `record.py check` and settle what it reports → retrospective → **stop for the human**. No deploy, publish or push. Give only the dashboard path and any questions, including which of the retrospective's suggested edits to apply (apply only those the user picks).
