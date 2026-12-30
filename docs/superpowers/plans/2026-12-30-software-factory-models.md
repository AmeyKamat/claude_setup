# Software Factory Models Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give each kind of software-factory work a set model and add a Haiku researcher.

**Architecture:** Prompt-only change in `skills/software-factory/`. The orchestrator reads each agent's model from `SKILL.md` and each agent file's heading, so both must agree.

**Tech Stack:** Markdown; existing Python `unittest` for the record scripts.

**Spec:** `docs/superpowers/specs/2026-12-30-software-factory-models-design.md`

## Global Constraints

- Haiku: `researcher`, `clerk`. Opus: `product-manager`, `system-designer`, `ui-designer`, `planner`. Sonnet: orchestrator, `tester`, `implementer`, all critics, `holistic`, `retrospective`.
- No change to stages, critic roster, round limits, scripts or dashboard.
- Task 2 overrides Task 1 wherever they differ on inputs, replies or who writes notes.
- Ask before committing. Leave the existing changes to `claude_md/CLAUDE.md` and `status_line/statusline.js` alone.

## Review Focus

- A later stage asks a new question: the researcher appends to `research.md`, never overwrites it.
- `research.md` is silent or vague on a detail: the reader opens the source, never guesses.
- Research that cannot be answered: recorded as unknown, not filled with a guess.

---

### Task 1: Models and researcher

**Files** (under `skills/software-factory/`):
- Create: `agents/researcher.md`
- Modify: `SKILL.md`, `agents/{product-manager,holistic,retrospective,clerk}.md`, the 17 files in `agents/critics/`

- [ ] **Step 1: Create `agents/researcher.md`**

```markdown
# Researcher (haiku)

Find facts for the other agents: the project's code, docs and conventions, and the web when the question needs it. No design, plans or product code.
Write to the output path, appending under a heading per question and never removing earlier notes: each fact with its source (`file:line` or URL), exact names and values. What you could not find, list as unknown; never guess.
Reply `DONE <path>`.

Use your own scratch subfolder. Do not spawn agents. Wait on long commands with background runs or Monitor, never polling. Reply briefly; no file dumps.
```

- [ ] **Step 2: Change the headings**

`(opus)` → `(sonnet)` in `holistic.md`, `retrospective.md` and all critics. `(sonnet)` → `(opus)` in `product-manager.md`.

- [ ] **Step 3: Edit `SKILL.md`**

- Critics column heading: `sonnet`. Spec author: `product-manager` opus. Final row: `holistic` sonnet, then `retrospective` sonnet.
- Under the table, add: `researcher` (haiku) does all research.
- Add a paragraph: **Research.** Before the spec, dispatch a researcher with the mission; output `research.md`. When a later author or critic needs a new fact from a wide search or the web, dispatch another to append to it. Every author and critic gets `research.md` as an input, reads it first, and opens source files only for exact detail it lacks. Handoff: researchers write none.
- Records list: add `research.md`.

- [ ] **Step 4: Edit the other agent files**

- `product-manager.md`: "Read the project first" → "Read `research.md` first, then the project only where it falls short".
- `clerk.md`: remove "web searches" from the chores.

- [ ] **Step 5: Verify**

Run from `skills/software-factory`: `grep -rn '(opus)' agents`
Expected: exactly `product-manager.md`, `system-designer.md`, `ui-designer.md`, `planner.md`.

Run: `grep -c '(sonnet)' agents/critics/*.md | grep -c ':1$'`
Expected: `17`

Run: `python3 -m unittest discover -s scripts`
Expected: `OK`

- [ ] **Step 6: Review the diff, then ask before committing**

`git diff --stat -- skills/software-factory` shows only the files listed above; `researcher.md` shows as untracked.

---

### Task 2: Handoff notes only, short replies

**Files** (under `skills/software-factory/`):
- Modify: `SKILL.md`, every file in `agents/` and `agents/critics/`

- [ ] **Step 1: `agents/handoff.md`** applies to every agent. Read your stage's or unit's notes first; they give inputs, output path and findings. The orchestrator writes its notes with `--by orchestrator`, using the same command.
- [ ] **Step 2: `SKILL.md` dispatch and records.** Dispatch is `Read <agent file> and <skill dir>/agents/handoff.md. Records: <path> Skill: <dir> Stage|Unit: <id>` plus model. Remove "Authors also get…", "The clerk also gets…", "Critics and the clerk write none" and Task 1's "researchers write none". Critics run `record.py verdict` themselves; the clerk no longer relays verdicts.
- [ ] **Step 3: Replies.** Each agent file replies with one status word: `DONE`, `HAPPY` or `CHANGES`. Paths, counts, pass/fail numbers and concerns go in the note. Only `product-manager` still replies `QUESTIONS` with the questions.
- [ ] **Step 4: `SKILL.md` user output.** The orchestrator writes nothing to the user except questions (including approvals and human-only actions) and the dashboard path, at start and at Finish. This replaces the Finish report list and "show the approved spec's path".
- [ ] **Step 5: Verify.** `grep -rnE 'Reply .*<path>|write none' agents SKILL.md` prints nothing, and `python3 -m unittest discover -s scripts` prints `OK`.
