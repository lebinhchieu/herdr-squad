# 04 Size rules agree with ADR 0030 and 0036

Status: done
Blocked by: none
Aim: no composed rule contradicts an accepted ADR
Estimate: 45m
Depends on: none

## Why
ADR 0030 puts the Team Lead on every team and gives the plan to the Manager. ADR 0036 lets a scope have no QA (the checker is then `evidence`). Three rule lines still say otherwise:

| Line | Says | ADR says |
|---|---|---|
| `templates/squad/process/sizes.md:13` | Team Lead "out: the Manager plans" | always on (0030) |
| `sizes.md:138` | the Manager adds a Team Lead at 4+ tasks | always on (0030) |
| `sizes.md:210` | Plan owner: "Team Lead, then Manager" | the Manager owns the plan (0030); `who.md:36` agrees |
| `merge.md:32` (MRG-2) | "both checkers passed the sha" | the checkers are the live QAs, or `evidence` (0036) |

## Technical AC
- T1 `sizes.md` drops the Team Lead row from the optional-role table and the 4+ tasks clause from line 138. The duty table gives Plan to the Manager and Developer spawning to the Team Lead.
- T2 MRG-2 says "every checker of the task passed the sha (`squad-merge-check` lists them)".
- T3 `squad-process lint` passes. No rule id changes, so no tombstones are needed.
- T4 Tests: `grep -rl 'the Manager plans\|both checkers\|Team Lead, then Manager' tests/` and run every hit (goldens included), plus `tests/test_sizes.py` and `tests/test_processlint.py`.

Files: `templates/squad/process/sizes.md`, `templates/squad/process/merge.md`, goldens the grep finds.

## Comments
- 2026-12-21: built on branch `squad-eval-fixes` (uncommitted). Changed from T1: `test_sizes` requires a Team Lead row in SIZE-1, so the row stays and now says always on (ADR 0030), never out. SIZE-22 splits Plan (Manager) from Developer spawning; the row count in test_sizes goes 12 -> 13. Lint clean. Tests: test_sizes, test_processlint, test_rules_contract, test_templates, test_process_writing, test_squad_merge_check: OK.
