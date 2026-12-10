# 02 Cut the slowest /squads step

Status: ready-for-agent
Spec: `.scratch/squads-pane/spec.md`
Blocked by: 01
Aim: The slowest /squads step is cut
Estimate: 2h
Depends on: 01
Files: `hooks/squads/`, `hooks/register.tsx`, `bin/squadtree.py`, `bin/squadboard_list.py`, `bin/squadtickets.py`, `bin/squadboard_git.py` and their tests; exact list from 01's fix plan

## Problem

01 names the slowest step. This ticket cuts it. The pane stays read-only: it writes no file and runs only `squad-tree` (ADR 0026), so a fix may use memory (the atoms), fewer or batched git calls, or an earlier background run, not a cache file.

## Change

Make the fixes named in `## Fix plan for 02` of `.scratch/squads-pane/measure.md`. Constraints: JSON version stays 1 and additive only; the pane still writes nothing and runs only `squad-tree`; a number in the pane stays the board's number (same code, ADR 0026). If 01 found that the real cost needs a cache file, do not build it: BLOCKED 02 to the Team Lead with the numbers, so the Manager asks Chieu.
Candidates in the order I would try them: (a) on open, draw the last good tree at once (mark it "refreshing" with its age) and replace it when the run ends; (b) one background `squad-tree` at `session.start` (a run only, never a write; skipped when the active repo has no `.claude/squads`); (c) the active squad first; (d) batch the `git` calls in `squadtickets._branch_copies` and `squadboard_git` into one per squad.

## AC

- AC1: against the numbers in 01: the stage named slowest drops by at least 40 percent in `wpw` (3-run median, same method as 01), or the first draw has data in under 300 ms warm; both measured and quoted in `evidence.md`.
- AC2: output identical: `squad-tree --json` on a scratch squad matches the output before the change except `generated` (and any additive field, named in `## Review`); `tests/test_squadtree.py` passes.
- AC3: the pane writes no file and starts no process except `squad-tree` (existing tests for this keep passing; add one only if the change touches that path).
- AC4: a refresh failure still keeps the last good tree and shows the error row (existing behaviour, tested).
- AC5: `hooks/squads` tests pass (`claude plugin test` as `tests/test_po_inbox_mod.py` runs it, or the named hook test file) and, for text the mod shows, `tests/test_instructions.py`.

Technical:
- T0 (TL): tests run as `python3 tests/<file>.py` (no pytest here).
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass. Run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` (SQ-10) and quote the result in `## Behaviour`. No test newly skipped. No full suite: it is asked later through the Manager.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` (a real run of the changed command, output quoted) and `## Review` (your own check of each AC and of the diff). The HANDIN evidence check must exit 0.
- T3: write tests only for these AC; extend an existing test file before adding a new one.

- T4 (TL, SQ-27): read this ticket and its `Files:` (at most 4 more files) before your first Edit or Write; no Edit, Write or STATUS by turn 15: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead. Run `squad-usage` with each commit; end HANDIN with `ctx <n>k`.
- T5 (TL, SQ-26): HANDIN quotes `git merge-base --is-ancestor <previous passed sha> HEAD` (stacked branch).

## Comments
