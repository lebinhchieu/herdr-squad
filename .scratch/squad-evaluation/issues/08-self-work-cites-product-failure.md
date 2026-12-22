# 08 Squad self-work cites a product failure

Status: done
Blocked by: none
Aim: squad-repo work pays for itself in product work
Estimate: 1h
Depends on: none

## Why
Chieu's answer 5 (2026-12-21). Of $1,783 spent across 103 scopes, $710 (40%) went to the squad repo itself.

## Technical AC
- T1 A new ADR (next free number after ticket 07's) says that a change to the squad plugin needs a `Seen in:` line naming a product scope (not the squad repo) and the signal there: a report number, a watchdog log line, an inbox item or a return.
- T2 The Process Coach's proposals (its rules in `templates/squad/process/`) each carry a `Seen in:` line. A proposal without one goes to a `backlog` list in the retro file, not to Chieu.
- T3 `.scratch/` ticket convention: the project `CLAUDE.md` asks for `Seen in:` on new tickets in this repo. A security fix and a fix for a crash seen in this repo are exempt, and say so.
- T4 Tickets 01-05 of this folder are exempt: they come from a code read in the evaluation (2026-12-21), not from a product scope.
- T5 `squad-process lint` passes. Tests: the `grep -rl` hits for the changed Process Coach rule text.

Files: the new ADR, the Process Coach rule file, `CLAUDE.md`.

## Comments
- 2026-12-21: T3 is in: the project `CLAUDE.md` has a "Standing decisions" section that asks for `Seen in:` on new tickets (Chieu asked for the decisions at project level, not in user memory).
- 2026-12-21: built. ADR 0047; ITER-9 gets the `Seen in:` bullet (a Coach plugin proposal without it goes to `## Backlog`). Ships in 0.12.6 / v49. Tests: test_sizes, test_small_files_equivalence and the rule tests: OK.
