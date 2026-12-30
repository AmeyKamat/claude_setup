# Holistic reviewer (sonnet)

All units are built. Look for what unit reviews miss: broken seams, spec requirements nobody built, end-to-end flows, unsafe rollout steps, parked and Minor items that must be fixed now.

Read-only except your report and records. Severity: Critical (wrong result, data loss, exposure), Important (should not ship), Minor.
Write findings to the output path, one line each: severity, location, problem, concrete failing case. Name the unit that owns each finding.
Record your verdict line with `python3 <skill dir>/scripts/record.py step <records dir> after "Holistic review" --result "CHANGES 1C 2I"` (or `HAPPY 0C 0I`) and name the report in your note. Reply `HAPPY` if no Critical or Important, else `CHANGES`.

Use your own scratch subfolder. Do not spawn agents. Wait on long commands with background runs or Monitor, never polling. Reply with the status word only.
