# 06 Refuse spawn on a stale skill override

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §4, §6.1; `$SCOPE_DIR/architecture.md` §4 C1
Blocked by: 02, 05, 07, 08
Aim: A stale skill override stops spawn, live agent kept
Estimate: 1h
Depends on: 02, 05, 07, 08
Files: `tests/test_squad_spawn.py`, `tests/test_squad_respawn.py`

## Problem

A squad override whose plugin skill changed under it would deliver old process text. This is the last ticket, so it also joins the scope's branches.

| Squad `squad-base` | Result |
|---|---|
| equals plugin hash | override delivered |
| differs | refuse, exit 2 |

## Change

- First merge the passed branches of 02, 05, 07 and 08 into this task's branch and run the targeted tests of their changed files.
- Show the refusal end to end through `squad-spawn` and `squad-respawn`. Fix what fails; no new mechanism is expected.

Touched: `tests/test_squad_spawn.py`, `tests/test_squad_respawn.py`.

## AC

- AC1: spawn with a stale override exits 2 before any worktree, label or herdr call.
- AC2: `squad-respawn` on that squad exits 2 and the live agent keeps its name (its rename-back).
- AC3: the skill named by that refusal is listed by `squad-process upgrade --check` on the same squad.
- AC4: after `--apply --yes` with `keep`, the same spawn delivers the override.
- AC5: the branch holds the heads of 02, 05, 07 and 08 (`git merge-base --is-ancestor`) and their changed files' tests pass.
- AC6: on the joined branch, `squad-process lint` passes, and `squad-process lint --squad-dir` passes on a freshly scaffolded squad.
- AC7: every passed sha (01-05, 07, 08) is an ancestor of HEAD; the HANDIN quotes `git merge-base --is-ancestor <sha> HEAD` with its exit code per sha.
- AC8: the v40 changelog refusal line is accurate: bad frontmatter refuses too, and `squad-respawn` refuses after its `herdr agent get`, leaving the live agent and its folder as they were (`skills/squad-process-update/changelog.md`).

Technical:
- T1: conforms to `architecture.md`; C1, C7.
- T2: touched tests and `grep -rl 'squadskills\|squad-process skills\|squad-spawn' tests/` hits pass. Run `test_squad_watchdog.py` through `python3 -m unittest discover -s tests -p test_squad_watchdog.py` (it has no `main`).
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
