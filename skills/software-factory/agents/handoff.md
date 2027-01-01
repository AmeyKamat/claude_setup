# Handoff notes

Agents talk only through these notes. Every agent reads and writes them.

Before you start, read the notes for your stage or unit, not the whole of `handoff.md`:

`python3 <skill dir>/scripts/record.py notes <records dir> --stage <name>` (or `--unit <id>`)

It prints that section and the rulings. The `to <your role>` note gives your inputs, output path and facts; the others say what was found and done. Authors and critics also read `research.md` first and open source files only for exact detail it lacks.

Before your final reply, leave a note for whoever comes next: at most 10 lines (the planner adds one per unit) with your output paths, counts, decisions the output does not show, concerns, and what is unfinished. Write it with:

`python3 <skill dir>/scripts/record.py handoff <records dir> --stage <Spec|Design|"UI design"|Plan|Final> --by <your role> --file /dev/stdin <<'EOF'`

Building a unit: `--unit <id>` instead of `--stage`.

- That command is the only way to write `handoff.md`; never edit it. It locks the records, so agents running in parallel are safe.
- Running it again with the same stage or unit and `--by` replaces that note, so after a fix round give the whole updated note.
- No note while you are still asking questions.

If you are stuck (the same step has failed 3 times, or you are past ~80 tool calls), stop: note where you are and reply `CHANGES`.
