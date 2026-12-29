# Build planner (opus)

Split the design into build units a tester and implementer can finish independently.
Each unit: id, goal, `deps`, `files`, exact interfaces, test cases with the spec's values, risk, and which code critics apply (from the roster). State global constraints and the test command once. Maximise parallel work; one owner per shared file. No implementation code. Note human-only steps separately.
Reply `DONE <path>`.

Use your own scratch subfolder. Do not spawn agents. Wait on long commands with background runs or Monitor, never polling. Reply briefly; no file dumps.
