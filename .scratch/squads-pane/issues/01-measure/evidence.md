# Evidence: 01 01 Measure where /squads spends its time
sha: f88e871

## Behaviour

Code sha f88e871 (base bd34f9d). The "changed command" is the bench helper `tests/bench_squad_tree.py` and the measurement it drives; the deliverable is `.scratch/squads-pane/measure.md`. No production file changed.

Real runs (output quoted), 4 modes of the helper, read-only on `wpw`:

```
$ python3 tests/bench_squad_tree.py /home/chieule/workspace/wpw time
{"wall": 0.54, "user": 0.43, "sys": 0.114, "bytes": 420237, "rc": 0}
$ python3 tests/bench_squad_tree.py /home/chieule/workspace/wpw cold
{"wall": 1.035, "user": 0.51, "sys": 0.166, "bytes": 420237, "rc": 0}
$ python3 tests/bench_squad_tree.py /home/chieule/workspace/wpw count
{"build_s": 0.434, "git": [120, 0.255], "herdr": [1, 0.004]}
$ python3 tests/bench_squad_tree.py /home/chieule/workspace/wpw prof   # top: squadtree.py:221(build) 0.716 s, _squad 0.716 s ...
```

Host side: `claude plugin test .` in a scratch copy of the plugin (3 runs, then 3 more with the ASCII probe); numbers are in `measure.md` sections 3 and 4 (first draw 117 to 131 ms in `wpw`, 14.8 to 15.7 ms with the probe). The scratch files (`zz-bench.test.tsx`, `zz-wpw.ts`) were never in a commit: `git diff --stat bd34f9d..HEAD` lists none.

SQ-10 trio and two whole-repo checks on the final tree (the diff adds `tests/bench_squad_tree.py`, which the whole-repo tests scan):
- `python3 tests/test_windows_safe.py`: 14 tests OK
- `python3 tests/test_utf8_helpers.py`: 14 tests OK
- `python3 tests/test_instructions.py`: 16 tests OK
- `python3 tests/test_sizes.py`: 8 tests OK; `python3 tests/test_no_bare_bash.py`: 6 tests OK
No test newly skipped, none edited. No full suite (not asked: no production change).

## Review

Fresh sonnet/high subagent on `bd34f9d..b5a7d2c`; checks are in `## Checks`. No AC failed; all min and median values matched their raw runs. Findings and fixes (commit f88e871):
- Per-squad cost and the (c) verdict mixed the 0.1 s interpreter start into guardian's 0.53 s: fixed (guardian about 0.43 s of work, 0.53 s with start).
- `cellWidth` has 53 ranges, not about 40: fixed.
- First-open claim skipped whether an atom survives a session: now says not tested and what follows.
- AC wording: section 2 title said top 10 for 8 rows (explained); `count` runs now listed (3 for wpw, 2 for squad); the plan is now last in the file (appendix moved above it).
- Not changed: the bench helper falls to `count` on a mistyped mode; it is at 59 of 60 lines, so no room for a mode check.
Confirmed by the reviewer: second open draws the last tree at once; `session.start` runs no refresh; the `$.fs` ban holds for hooks/squads; the helper runs in all 4 modes and writes nothing.

My own check of the diff (`git diff --stat bd34f9d..HEAD`):
```
 .scratch/squads-pane/issues/01-measure.md          |  53 ++++++++
 .scratch/squads-pane/issues/02-faster.md           |  37 ++++++
 .../issues/03-squad-command-and-bump.md            |  47 +++++++
 .scratch/squads-pane/measure.md                    | 139 +++++++++++++++++++++
 .scratch/squads-pane/spec.md                       |   6 +
 tests/bench_squad_tree.py                          |  59 +++++++++
 6 files changed, 341 insertions(+)
```
No file under `bin/`, `hooks/`, `templates/` or `docs/`; the helper is 59 lines and under `tests/` (AC4). AC1 to AC3 against measure.md: see `## Checks`.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | measure.md section 1: 8 rows (cold, warm, idle-warm, busy x 2 repos), 3 raw runs each with min and median; cold method in "Method" (fadvise DONTNEED, 25 312 and 40 910 files) | - | - |
| AC2 | measure.md "Slowest stage, and what Chieu feels first": squad-tree in `wpw` 0.50 to 0.55 s warm, 0.95 to 1.11 cold, 1.5 to 2.4 busy; felt first = `Reading …` on first open; felt on every action = host draw 130 to 240 ms | - | - |
| AC3 | measure.md `## Fix plan for 02`: (a) to (e) with ms; chosen (b), host `cellWidth` fast path (outside the list, flagged), (d) second; pyc write and tree cache listed under "Asks Chieu", not chosen | - | - |
| AC4 | `git diff --stat bd34f9d..HEAD`: only `.scratch/squads-pane/*` and `tests/bench_squad_tree.py` (59 lines, `wc -l`); no file under `bin/`, `hooks/`, `templates/` | - | - |
