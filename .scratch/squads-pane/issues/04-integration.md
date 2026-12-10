# 04 Integrate start-resume into squads-pane

Status: ready-for-agent
Spec: `.scratch/squads-pane/spec.md`
Blocked by: 03
Aim: Both scopes' branches meet on one tested branch
Estimate: 1h 30m
Depends on: 03
Files: `tests/test_squadtree.py`, `hooks/squads/fixtures/tree.json`, `hooks/squads/fixtures/tree-herdr-down.json`, `hooks/squads/squads.test.tsx` (conflict fixes only)

## Problem

start-resume (closed, branch `squad/plugin/start-resume/plugin-dev-startres-4` at 1865f64) and this scope both change `tests/test_squadtree.py` and the two `tree*.json` fixtures, so the branches are related (SQ-6). The PO merges one branch: this task makes it.

```diagram
squads-pane 03 (passed) ──┐
                          ├─> merge ─> tests ─> HANDIN
start-resume 04 (1865f64) ┘
```

## Change

- Spawn with `--base <squads-pane 03 passed branch>`. Merge `squad/plugin/start-resume/plugin-dev-startres-4` into it (a merge commit, no rebase). Resolve conflicts: the fixtures are generated, so regenerate them with `python3 tests/test_squadtree.py --regen` after the merge and check the diff keeps both sides' entries (`resume-session`, `resume-lazy`, and any squads-pane change). The pane press key in `hooks/squads/squads.test.tsx` and `tests/test_squadtree.py` follows the real order of the command rows.
- Run the targeted tests of everything either side touched (`git diff --name-only main HEAD`, then `grep -rl` over `tests/`). The full `--tz` run is the suite owner's step ([GOAL-6b]): the Developer runs it only after the Team Lead relays Chieu's yes (the ask goes through me and blocks nothing); until then quote the targeted run and say so.

## AC

- AC1: every passed sha of both scopes is an ancestor of HEAD: `git merge-base --is-ancestor <sha> HEAD` exit 0 for 5263dff, 3c1e1d3, f438db2, 1865f64 and the three squads-pane shas, each quoted in HANDIN (SQ-26).
- AC2: `git diff --stat <squads-pane 03 sha>..HEAD` shows only the start-resume files plus conflict fixes; no squads-pane file changed other than a conflict line.
- AC3: `tests/test_squadtree.py`, `tests/test_squadcommands.py`, `tests/test_squad_start.py`, `tests/test_squadpick.py` and the `hooks/squads` tests pass on the merged branch.
- AC4: `python3 tests/test_squadtree.py --regen` on the merged branch leaves no diff (the fixtures are current).
- AC5: `squad-start --list` and the `/squads` fixtures still agree on the command ids (`resume`, `resume-lazy`, `resume-session`), quoted.

Technical:
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass; `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` pass and are quoted in `## Behaviour` (SQ-10). No test newly skipped.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` and `## Review`; the HANDIN evidence check exits 0.
- T3 (TL decision): after the merge and regen, in one extra commit: sync stale `hooks/squads/fixtures.ts`, press `c3` (Board) at `squads.test.tsx:87`, fix the `pane-text:14` docstring (all three need start-resume's resume-lazy rows; 03 could not merge 1865f64). AC: hooks/squads tests pass with the c3 press.

## Comments
