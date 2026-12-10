# Evidence 01: merge origin/main
sha: 939ab55
## Behaviour
Merge commit `fe50429` (parents `bcf662f`, `bee7bae`). The only conflict was `skills/squad-process-update/changelog.md`.

- `git merge-base --is-ancestor bee7bae HEAD`: exit 0. `git merge-base --is-ancestor bcf662f HEAD`: exit 0.
- Headings: `1:## v41 — unreleased`, `18:## v40 — 2026-12-06`; no `<<<<<<<`, `=======` or `>>>>>>>` line.
- v40 block against `bee7bae`'s: identical. v41 block against `bcf662f`'s old block: only the heading line differs.
- `git diff --name-only <merge-tree of bcf662f and bee7bae> fe50429`: `skills/squad-process-update/changelog.md` only.
- `.claude-plugin/plugin.json`: `"version": "0.11.9"`.
- 14 test files of AC5, each exit 0, counts from `python3 -m unittest`: squadtickets 22, old_language_inventory 2, promotion_0_6_0 3, squad_log_message 24, squad_respawn 35, squadruntime 74, squad_spawn 133, squad_start 49, squadtask 22, squadupgrade 50, squad_watchdog 123 tests. Run as scripts, squadtickets, squadupgrade and squad_watchdog run only part or none of their tests (same on base).
- SQ-10 files: test_windows_safe 14, test_utf8_helpers 14, test_instructions 16 tests, all OK.
- `bin/squad-process lint`: exit 0, no output.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `git merge-base --is-ancestor` bee7bae HEAD, bcf662f HEAD: exit 0, 0 | `git merge-base --is-ancestor bee7bae 939ab55`; `git merge-base --is-ancestor bcf662f 939ab55`; `git log -1 --format=%p fe50429` | `git merge-base --is-ancestor` bee7bae, bcf662f at 939ab55: exit 0, 0 |
| AC2 | `diff` of v40 vs bee7bae: identical; v41 vs bcf662f block: heading only; `grep` markers: none | `diff` of each changelog block against `bee7bae` and `bcf662f`; `git grep -nE -e '^<{7}' -e '^={7}' -e '^>{7}' 939ab55` | changelog blocks vs bee7bae and bcf662f: heading-only change; 0 markers: pass |
| AC3 | `git diff --name-only <merge-tree> HEAD`: changelog and .scratch/process-coach/ only | `git merge-tree --write-tree bcf662f bee7bae`, then `git diff --name-only <tree> 939ab55` | `git diff --name-only <merge-tree> 939ab55`: changelog and 2 .scratch files: pass |
| AC4 | `grep '"version"' .claude-plugin/plugin.json`: 0.11.9 | `git grep version 939ab55 -- .claude-plugin/plugin.json` | plugin.json version 0.11.9: pass |
| AC5 | 14 test files exit 0; `-m unittest`: squadtickets 22, squadupgrade 50, watchdog 123 OK; `bin/squad-process lint` exit 0 | `cd tests && python3 -m unittest <file>` for the 14 files, `test_squadboard_tasks`, `test_processlint`; `bin/squad-process lint` | 14 files `python3 -m unittest`: 581 OK; `squad-process lint` exit 0: pass |
| AC6 | `.scratch/process-coach/issues/01-merge-origin/evidence.md` committed | `git diff --stat fe50429 939ab55` | `git show --name-only 939ab55`: evidence.md committed: pass |

## QA whitebox

### QA whitebox: ticket 01 (merge origin/main)

Sha `939ab55` (merge `fe50429`, parents `bcf662f` `bee7bae`). Run in a detached worktree. **Verdict: PASS.**

#### Checks
| AC | Result |
|---|---|
| AC1 | `merge-base --is-ancestor` of `bee7bae` and `bcf662f`: exit 0, 0 |
| AC2 | v40 block byte-identical to `bee7bae`'s (1787 B); v41 block differs from `bcf662f`'s only in the heading; no marker in the tree; v41 sits above v40; the file differs from `bee7bae`'s only by the added top block |
| AC3 | diff against the `merge-tree` result: the changelog and 2 files under `.scratch/process-coach/` |
| AC4 | `plugin.json` version `0.11.9` |
| AC5 | all run with `python3 -m unittest`, all OK: watchdog 123, squadtickets 22, old_language_inventory 2, promotion_0_6_0 3, log_message 24, respawn 35, squadruntime 74, spawn 133, start 49, squadtask 22, squadupgrade 50, windows_safe 14, utf8_helpers 14, instructions 16. Extra grep hits not in the ticket list: squadboard_tasks 26, processlint 31, both OK. `bin/squad-process lint` exit 0 |
| AC6 | `01-merge-origin/evidence.md` committed |

#### Other
- GOAL-3b (`shared/contracts/skills.md`): the merge changes none of `bin/squad-spawn`, `bin/squad-respawn`, `bin/squadskills.py`, `bin/squadrules.py`, `templates/` against `bcf662f`. Spawn and respawn tests pass.
- `bin/squad-watchdog` keeps both sides: the skills-base `newline="\n"` write (near line 1054) and origin's change.
- REV-2b: no migration authored here; the v40 Deploy line is origin's text, unchanged.

#### Follow-ups (not blocking)
- `tests/test_squadtickets.py:64` and `tests/test_squadupgrade.py:634` call `unittest.main()` mid-file, so a script run skips the classes below it (16 and 9 tests). `evidence.md` therefore reports 6 and 41 instead of 22 and 50. Same layout on `bee7bae` / `bcf662f`. Fix: move the call to the end.
- `tests/test_squad_watchdog.py` has no `unittest.main()`, so a script run runs nothing and exits 0.

## QA blackbox

### QA blackbox, ticket 01, sha 939ab55: PASS

Own detached checkout of 939ab55; SQUAD_*/SCOPE_DIR/GOAL_DIR unset for lint and tests. No UI, so no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | `git merge-base --is-ancestor` bee7bae and bcf662f against 939ab55; merge parents | both exit 0; fe50429 has parents bcf662f, bee7bae | pass |
| AC2 | live | compared changelog blocks with bee7bae and bcf662f; searched marker lines | `v41 — unreleased` (line 1) above `v40 — 2026-12-06`; v40 and all older blocks identical to bee7bae; goal block differs only in its heading; 0 markers | pass |
| AC3 | live | `git diff --name-only <merge-tree> 939ab55` | changelog and 2 files under `.scratch/process-coach/` | pass |
| AC4 | live | read `.claude-plugin/plugin.json` version | 0.11.9 | pass |
| AC5 | live | 14 files with `python3 -m unittest`; `bin/squad-process lint` | 581 tests, all OK; lint exit 0 | pass |
| AC6 | live | `git show --name-only 939ab55` | evidence.md committed | pass |

#### Follow-ups (no AC broken)
- Run as scripts, some test files run only part of their tests: test_squadtickets 6 of 22, test_squadupgrade 41 of 50, test_squad_watchdog 0 of 123 (all exit 0). Evidence and check table counts for these come from the script form. Same script-run counts on base bcf662f (6, 41, 0; origin bee7bae: 6, 36, 0), so not caused by this merge. Check whether `tests/run_suite.py` runs all of them.
