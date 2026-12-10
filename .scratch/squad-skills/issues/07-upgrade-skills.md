# 07 Upgrade handles squad skill copies

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §4, §9; `$SCOPE_DIR/architecture.md` §4 C7
Blocked by: 01
Aim: Upgrade offers keep or take for outdated skill copies
Estimate: 3h
Depends on: 01
Files: `bin/squadupgrade.py`, `tests/test_squadupgrade.py`

## Problem

A refused spawn points at `squad-process upgrade --check`, which knows nothing about skills.

| Row | `keep` | `take` |
|---|---|---|
| stale | new `squad-base` | squad copy backed up |
| clash | add `squad-base` | squad copy backed up |
| orphan | drop `squad-base` | squad copy backed up |

## Change

- `bin/squadupgrade.py`: `--check` adds a **Skills** part from `squadskills.classify` against the new plugin; flagged rows exit 3.
- `--apply` takes `--resolve sq-<name>=<keep|take>` through the same flags and the same `--yes` gate as rules. No second approval path.
- `take` backs the squad skill folder up under `squad-backups/` before removing it (`_backup` copies only the overlay today).
- The "already on plugin, nothing to do" exit must not skip a skill row.
- `upstream` also lists squad copies marked `squad-upstream: proposed`, with why and body.
- Each applied row goes into `process-log.md`.
- Do not edit `squadskills.py`; tickets 04 and 05 own it.

Touched: `bin/squadupgrade.py`, `tests/test_squadupgrade.py`.

## AC

- AC1: `--check` lists stale, clash and orphan rows with their `--resolve` line and exits 3; a clean squad folder adds no decision.
- AC2: `--apply` with a skill or rule choice missing, or without `--yes`, writes nothing at all (overlay, pin, skill folders).
- AC3: `keep` and `take` give the table's result, after which the seam no longer refuses; `take` leaves a backup; each applied row is in `process-log.md`.
- AC4: a skill row is applied even when the pin does not move.
- AC5: `upstream` lists a proposed squad copy.

Technical:
- T1: conforms to `architecture.md`; C7.
- T2: touched tests and `grep -rl 'squadupgrade\|squad-process upgrade\|squad-process upstream' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
