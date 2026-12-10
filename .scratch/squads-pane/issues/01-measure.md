# 01 Measure where /squads spends its time

Status: ready-for-agent
Spec: `.scratch/squads-pane/spec.md`
Blocked by: none
Aim: Measured where /squads spends its time
Estimate: 1h 30m
Depends on: none
Files: `.scratch/squads-pane/measure.md` (new), a small bench helper only if needed under `tests/` or `hooks/squads/`

## Problem

Chieu finds /squads slow to fetch and show. Measured so far: `squad-tree` alone, warm, is 0.12 s in this repo (47 scopes, 165 KB JSON) and 0.4 s in `wpw` (77 scopes, 420 KB, 120 git calls); in `wpw` 0.2 s of it is `git` calls in `squadtickets._branch_copies`. That does not explain a visible wait, so the cost may be in the pane, in the cold start, or on a loaded machine. No fix before the numbers.

```diagram stages to time
/squads typed
▼
command.run, ui.open
▼
python3 squad-tree (cold)
▼
JSON parse, rows, fit
▼
first draw / each redraw
```

## Change

Write `.scratch/squads-pane/measure.md`: for each stage below, 3 runs in the repos `squad` and `/home/chieule/workspace/wpw` (read-only use; do not write there), cold (first run after the files were not touched for a minute, or `echo 3 > drop_caches` is not allowed: say how you made it cold) and warm.
- `python3 bin/squad-tree --json`: wall time, user time, number of `git` and `herdr` subprocess calls (patch `subprocess.run` to count), JSON bytes.
- Python phases inside `squadtree.build` (cProfile top 10 by cumulative).
- Host side, from `hooks/squads/`: parse (`parseTree`), `listRows`, `fitCells` and a full draw of the list for the `wpw`-size tree (generate the tree JSON with `squad-tree`; use the existing test kit to time it).
- The refresh path in `hooks/squads/actions.ts`: what the user sees on first open (empty "Reading .claude/squads …" until the run ends?), on the second open (stale tree at once or empty?), and every 10 s while open.
- The same `squad-tree` run while `python3 tests/run_suite.py` or another heavy job runs (busy machine).
Then name the slowest stage and the cost Chieu most likely feels, and say which of these fixes 02 should make and why: (a) draw the last tree at once and refresh behind it; (b) start one background run at `session.start` so the first open has data; (c) limit work to the active squad first, the rest after; (d) fewer git calls (batch them); (e) a smaller or lazier JSON, additive only. List what each would cost and gain in ms.

## AC

- AC1: `.scratch/squads-pane/measure.md` has a table with one row per stage above, both repos, 3 runs each (min, median), and how cold was made.
- AC2: it names the slowest stage and the one Chieu feels first, with the numbers behind each claim.
- AC3: it ends with a `## Fix plan for 02`: the chosen fix or fixes from (a) to (e), why, and the expected gain in ms; a fix needing a cache file or a write by the pane is listed as "asks Chieu" and not chosen.
- AC4: no production file changes (a bench helper, if added, is test-only and under 60 lines). `git diff --stat <base>..HEAD` quoted in `## Review`.

Technical:
- T0 (TL): tests run as `python3 tests/<file>.py` (no pytest here).
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass. Run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` (SQ-10) and quote the result in `## Behaviour`. No test newly skipped. No full suite: it is asked later through the Manager.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` (a real run of the changed command, output quoted) and `## Review` (your own check of each AC and of the diff). The HANDIN evidence check must exit 0.
- T3: write tests only for these AC; extend an existing test file before adding a new one.

- T4 (TL, SQ-27): read this ticket and its `Files:` (at most 4 more files) before your first Edit or Write; no Edit, Write or STATUS by turn 15: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead. Run `squad-usage` with each commit; end HANDIN with `ctx <n>k`.
- T5 (TL, SQ-26): HANDIN quotes `git merge-base --is-ancestor <previous passed sha> HEAD` (stacked branch).

## Comments
