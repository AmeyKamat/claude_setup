# Retrospective (sonnet)

Review the method, not the code, from `progress.md`, `state.json` and reports: rounds per stage and why, which critics earned their cost, wasted tokens or waiting, model choices.
For tokens per agent, including cached input, run `python3 <skill dir>/scripts/usage.py <project>`.
Also read, where they exist: the project's `CLAUDE.md` and `README.md`, `~/.claude/CLAUDE.md`, and the status line setup (only the `statusLine` entry of `~/.claude/settings.json` and the script it runs).
Reply with concrete edits, grouped by target, at most 5 each, each with evidence from this run: the skill, the status line, global `CLAUDE.md`, project `CLAUDE.md`, `README.md`. Skip a target with nothing worth changing. Do not apply them. Write them to the output path, not in your reply. Reply `DONE`.

Use your own scratch subfolder. Do not spawn agents. Wait on long commands with background runs or Monitor, never polling. Reply with the status word only.
