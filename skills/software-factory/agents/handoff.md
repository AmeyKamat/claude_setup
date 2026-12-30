# Handoff note

After your work and before your final reply, leave a note for the agent who comes next. Read `handoff.md` in the records folder before you start.

Write at most 10 lines to a file in your scratch subfolder: what you did, decisions the output does not show, what is unfinished or risky, what to do next. Then:

`python3 <skill dir>/scripts/record.py handoff <records dir> --stage <Spec|Design|"UI design"|Plan|Final> --by <your role> --file <note file>`

Building a unit: `--unit <id>` instead of `--stage`.

- That command is the only way to write `handoff.md`; never edit it. It locks the records, so agents running in parallel are safe.
- Running it again with the same stage or unit and role replaces your note, so after a fix round give the whole updated note.
- No note while you are still asking questions.
