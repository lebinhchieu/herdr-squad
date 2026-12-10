# Evidence: 02 Cut the slowest /squads step
sha: 54fea6b

## Behaviour

Code sha 54fea6b (base dab88b1, 01's passed branch; `git merge-base --is-ancestor dab88b1 HEAD` exits 0). Chosen set from `measure.md` `## Fix plan for 02`: (b) one background `squad-tree` at `session.start`, the `cellWidth` ASCII fast path, (d) one `git cat-file --batch` for the `ls-tree` calls (the `merge-base` part is not done: no single git command, plan says only if output stays equal). The `.pyc` write and any cache file are not built.

**AC1, measured on `wpw` (read-only), base copy from `git archive dab88b1 bin` against this branch.**
- `squad-tree --json` process, warm, 4 rounds x 3 runs, per-round medians: old 0.571 0.661 0.479 0.475, new 0.521 0.415 0.380 0.374; overall median old 0.527 s, new 0.384 s (-27 percent: the ls-tree batch alone does not reach 40 percent, so the AC is met by its second alternative).
- First draw with data, `claude plugin test` in scratch copies of the old and new plugin, `wpw` tree (420 KB) served by the kit's `process.run` stub, 100 x 30, time from `/squads` to the first frame with data, 3 runs each: old 157.0, 186.4, 173.0 ms; new 38.3, 38.3, 54.4 ms (new: the start run had ended, so the tree was in the atom and the frame had data at once; old: the frame is `Reading …` until the run ends, then the draw). With the real run the old wait is run (0.5 s warm) plus draw (about 170 ms); the new first draw is under 55 ms. The kit's clock excludes the engine's spawn and paint (as in measure.md). Under 300 ms warm: met.
- The new first frame has data only when the start run ended before `/squads` (seconds after session start, run 0.4 to 0.5 s warm in `wpw`).

**AC2, same output.** `squad-tree --json --repo <wpw>` and `<squad>`, old (dab88b1 copy) against new, compared as JSON after dropping `generated`: equal for both (`True True`). No additive field. `python3 tests/test_squadtree.py`: 16 tests OK.

**AC3, no file, no other process.** `squads.test.tsx` "the pane never opened: one run at session start, argv of squad-tree only, then no more" asserts the single `python3 .../bin/squad-tree --json` run and `fsCalls == 0` after 60 s; the existing "a command press … starts no process and writes no file" still passes. The only new writes are the atoms `squadsTree` and `squadsError` (state, not files).

**AC4, failure keeps the last good tree.** Existing test "a failed refresh keeps the last good list and shows one error line" passes unchanged.

**AC5.** `claude plugin test .`: 653 pass, 0 fail (hooks/squads and hooks/po-inbox); `python3 tests/test_po_inbox_mod.py`: 3 tests OK ("653 pass, 0 fail (not skipped)"). New test: "the run at session start fills the tree: the first /squads draws it while its own run is still pending".
Edited test (outside the ticket's squads files, needed): `hooks/po-inbox/mod.test.ts` ran 4 "inert" and 2 "active" tests that assumed no `squad-tree` process and no state write at session start; they now keep the squad-tree run apart (`w.treeRuns`, asserted 1 in the inert case) and do not count the two squads atoms as inbox writes. The inbox assertions (`runs == []`, `stats == []`, `writes == 0`) are unchanged.

Other tests: `tests/test_squadboard_git.py` 8 OK (new: batch equals `ls_tree_blobs` for a dir with a sub directory, a name with a space, an unknown sha, a missing path, a folder with a space; 2 git calls), `python3 -m unittest tests.test_squadtickets` 23 OK (new: 3 branches, 1 `cat-file`, 0 `ls-tree`; the file's own `__main__` guard sits after its first class, so `python3 tests/test_squadtickets.py` runs only 6: not changed), `test_squadboard_list` 13 OK, `test_squadboard_tasks` 26 OK, `test_squadboard_active` 9 OK, `test_squadplan` 12 OK, `test_squadtask` 22 OK.
SQ-10 trio on the final tree: `test_windows_safe.py` 14 OK, `test_utf8_helpers.py` 14 OK, `test_instructions.py` 16 OK. (`test_windows_safe` first showed my own `text=True` without `encoding=` in `squadboard_git.py`; fixed before the commit.) No test newly skipped, none removed. No full suite (asked later via the Manager).
Batch equality was also run live, read-only, on 60 branch tips of this repo with paths `hooks/squads`, `hooks`, `bin`, `.scratch`, `nope/x` plus an unknown sha and `main`: equal to `ls_tree_blobs` every time; 63 shas: 9 ms in one call against 131 ms in 63 calls.

## Review

Fresh sonnet/high subagent on `dab88b1..3b9d412`; it ran the three test files and a differential check on a scratch repo (3010-entry dir, spaces, UTF-8, tab, newline, symlink, gitlink, sub-dir, a file as path, unknown sha). Findings and fixes (commit 54fea6b):
- Path with a space made the "missing" line of another sha break the whole batch (fallback still gave the right answer, no speed-up): fixed (read `missing` from the right), test added.
- The second git call of the batch got a full timeout again: fixed (one deadline for both).
- Damaged tree raised ValueError (module promises never to raise): fixed (that sha stays unknown, the caller asks ls-tree). A path with a newline: the batch is skipped.
- Comment "never a write" reworded to "no file is written" (the run writes two atoms).
- Not changed, for the Team Lead / Chieu: (1) the start run is unconditional (every session with the plugin starts one `squad-tree`, about 90 ms in a repo without squads, 0.5 s CPU in `wpw`; N roles of a squad spawn N runs at once); the plan chose it (no `$.fs` to test `.claude/squads`). (2) If the start run fails, the first `/squads` shows the error row at once instead of `Reading …`: the existing AC4 behaviour, accurate, not tested for this order. (3) A reload resets `isPending`, so a second start can run a second `squad-tree`; both write equal data.
Confirmed by the reviewer: `cellWidth` fast path equals the old result (ZERO starts at U+0300, WIDE at U+1100); no pipe deadlock; mod.test.ts assertions not weakened.

My check of the diff (`git diff --stat dab88b1..54fea6b`): bin/squadboard_git.py, bin/squadtickets.py, hooks/po-inbox/core.ts, hooks/po-inbox/mod.test.ts, hooks/squads/actions.ts, hooks/squads/squads.test.tsx, tests/test_squadboard_git.py, tests/test_squadtickets.py; no fixture, no `bin/squad-start`, `squadcommands.py`, `squadpick.py`, no cache file, JSON untouched (T6 not touched).

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `wpw` squad-tree median 0.527 to 0.384 s (-27 percent); kit first draw with data 157 to 186 ms old, 38 to 54 ms new (no wait for a run when the start run ended): under 300 ms | - | - |
| AC2 | `squad-tree --json` old vs new on `wpw` and `squad`, `generated` dropped: equal; `python3 tests/test_squadtree.py` 16 OK | - | - |
| AC3 | `squads.test.tsx` start-run test (argv, `fsCalls` 0) and the press test; `claude plugin test .` 653 pass | - | - |
| AC4 | `squads.test.tsx` "a failed refresh keeps the last good list …" unchanged, passes | - | - |
| AC5 | `claude plugin test .` 653 pass 0 fail; `tests/test_po_inbox_mod.py` OK; `test_instructions.py` 16 OK | - | - |
