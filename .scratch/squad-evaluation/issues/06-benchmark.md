# 06 Benchmark: one session vs pair vs squad

Status: done
Type: research
Blocked by: 01, 02, 03, 04, 05
Aim: know, with numbers, whether the full squad beats a cheaper setup on product work
Estimate: 2 days of runs, about 1h of Chieu's time
Depends on: plugin 0.12.6 (tickets 01-05)

## Why
Cost per listed task stayed flat ($2.97, $2.82, $2.90) while the coordination share of cost grew from 8% to 28%. No run has compared the squad with a cheaper setup on the same work.

## Arms

| Arm | Who | Gate |
|---|---|---|
| A one session | one Claude Code session: plan, build, self-test | its own tests |
| B pair | a Developer, then one fresh reviewer session on the sha | one PASS |
| C squad | the team `sizes.md` picks for the ticket | as today |

All arms use the same model settings as the squad's Developer (`settings/dev.json`) and the same `CLAUDE.md`.

## Tasks
- 6 past product tickets (not squad-repo work): 3 S and 3 M, with a known base sha, their AC, and a known outcome (merged diff, and any bug found later).
- Each arm starts from the ticket's base sha in a fresh worktree, with the ticket text only.
- Order is rotated per task so no arm always runs first on a cold cache.

## Measures

| Measure | How |
|---|---|
| Cost | transcripts priced as in `squad-report` (all sessions and subagents) |
| Wall time | first prompt to final sha |
| Chieu's time | inbox items and questions that needed him |
| Quality | hidden check: the merged diff's tests and later bug reports, run on each arm's sha; plus a blind judge session that scores the diff against the AC without knowing the arm |

## Decision rule (written before the runs)
- If B finds at least 90% of the defects C finds and costs at least 30% less, B becomes the proposed default team (ticket 09).
- If A does the same against B, A becomes the proposal for S tickets.
- Otherwise the full squad stays, and the result goes into the evaluation page.

## Technical AC
- T1 A runner script or a written procedure in this folder starts each arm the same way and records cost, wall time and sha in `results.json`.
- T2 `results.md` has one table per measure, the decision rule applied, and the raw numbers per task.
- T3 Budget cap: $250 across all runs. The Manager asks Chieu before going past it.
- T4 Chieu picks the 6 tickets (one inbox item with a proposed list).

## Comments
- 2026-12-21: run (Chieu: arm C from history, the 6 proposed tickets, cap $100, results in the product squad folder). Spend $20.31. Summary: `../benchmark-results.md`. Changed from the AC: one judge per ticket scored all three diffs (6 runs, not 18); the hidden check (the squad's merged tests on the arms' commits) was not run.
