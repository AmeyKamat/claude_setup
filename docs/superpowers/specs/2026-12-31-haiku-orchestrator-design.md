# Software factory: Haiku orchestrator with a Sonnet lead

## Intent
Cut orchestrator cost without losing judgment. Haiku runs the loop; Sonnet is called only when a decision needs thought.

## Goals
- Mechanical rules are enforced by `record.py`, not remembered.
- The orchestrator never makes a ruling itself.
- Non-goals: no change to authors, critics or their models; no rewrite of existing records.

## Approaches
1. Keep Sonnet as orchestrator: safest, no saving.
2. Haiku as is: cheapest, judgment calls at risk.
3. **Mechanical rules in `record.py` plus a Sonnet lead on demand (chosen).**

## record.py
- `next --cap N`: prints units ready to start (dependencies done, no file overlap with running units, under the cap). Units gain `--files`; `--cap` comes from the plan.
- `start`: rejects a name that is not `<stage or unit> <role>`, and an empty `--model` or `--task`. `clerk` and `researcher` are exempt from the name rule.
- `next` also prints `park <target>` when round 2 still wants changes (critics record verdicts, so the orchestrator would not see `verdict` output).

## Lead (`agents/lead.md`, sonnet, fresh each time)
Called when: an author replies `CHANGES`; something is parked; `check` reports problems; a choice arises that would otherwise be a ruling; a code critic may need adding after a fix; anything the skill does not cover.
It reads the notes and reports, records the ruling, writes what to do next in its handoff note, and replies `DONE` or `ASK` (the question is in the note; the orchestrator asks the user).

## Orchestrator
Keeps: dispatching, recording, relaying the user's words verbatim, asking questions.
Never: rules, decides for the user, or takes a destructive action, deploy or push.

## Running it
The orchestrator is whatever model the session uses, so start the factory after `/model haiku`. `SKILL.md` says so.

## Proof
Unit tests for the `record.py` rules. Then one small mission on Haiku, compared with a Sonnet run for missed steps, rework and tokens, before making it the recommended setup.
