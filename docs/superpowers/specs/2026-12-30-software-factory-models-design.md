# Software factory: a model for each kind of work

Status: approved 2026-12-30.

## Intent
Spend fewer Opus and Sonnet tokens without weakening the plan.

## Models
- Haiku: research (new `researcher` agent) and file I/O (`clerk`, unchanged).
- Opus: planning, meaning `product-manager` (was Sonnet), `system-designer`, `ui-designer`, `planner`.
- Sonnet: `tester`, `implementer`, every critic, `holistic` and `retrospective` (the last three were Opus). The orchestrator stays Sonnet.

## Research
The orchestrator sends one researcher before the spec; it writes `docs/factory/research.md`. Later stages append to it when they have a new question. Authors and critics read it first and open source files only where they need exact detail. Authors still do not spawn agents. The clerk no longer does web searches: that is research.

## Communication
- Agents talk through handoff notes. A dispatch prompt carries only the agent file, records path, skill folder and stage or unit. Inputs, output paths and facts go in a note.
- Every agent writes a note, critics, clerk and researcher included.
- Replies are one status word (`DONE`, `HAPPY`, `CHANGES`). Critics record their own verdicts.
- The orchestrator says nothing to the user except questions and the dashboard path. Everything else is read on the dashboard.
- Exception: questions for the user are passed and asked directly.

## Approaches
1. One researcher sent by the orchestrator (picked): shared reading, easy to track.
2. Each author sends its own Haiku helpers: sharper questions, but repeated reading and hard to track.

## Non-goals
No change to the stages, critic roster, round limits, record scripts or dashboard.

## Accepted risk
Sonnet critics may miss subtler security or design flaws than Opus would.
