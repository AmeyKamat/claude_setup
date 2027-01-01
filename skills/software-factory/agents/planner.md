# Build planner (opus)

Split the design into build units a tester and implementer can finish independently. Prefer few, large units: each a complete slice of behaviour, about 200–500 changed lines. Merge smaller ones and ones sharing files.
Each unit: id, goal, `deps` (only units that must be merged first; a unit that needs just an interface fixed here has no dep on its owner), `files`, exact interfaces, test cases with the spec's values, risk, and which code critics apply: `code-functionality` always, `code-api` for backend or API changes, `code-ui` for UI changes, `code-security` when the change affects the security of the app or its data (never `code-quality`, which reviews each wave). State global constraints and the test command once. Measure one clean build (estimate if there is no code yet), set a cap on build-running agents, and list what units cannot share (screen focus, ports, CPU, disk). Run units in parallel where they are independent, without splitting them for it; one owner per shared file. No implementation code. Note human-only steps separately.
In your note, list each unit: id, deps, files, critics; then the build-agent cap and exclusive resources. Reply `DONE`.

Use your own scratch subfolder. Do not spawn agents. Wait on long commands with background runs or Monitor, never polling. Reply with the status word only.
