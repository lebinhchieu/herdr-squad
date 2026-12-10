# 05 Lint checks rule and skill pointers

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §7, §8 L8, L9; `$SCOPE_DIR/architecture.md`
Blocked by: 03, 04
Aim: Lint checks that rules and skills point at each other
Estimate: 2h
Depends on: 03, 04
Files: `bin/squadrules.py`, `bin/squadrules_cli.py`, `bin/squadskills.py`, `tests/test_squadskills.py`

## Problem

A rule can name a skill its role never gets, and a skill can cite a rule that does not exist.

```diagram
rule: skill: sq-x
▼
sq-x is in the effective set
▼
reaches roles: and aware: of the rule
▼
body names `sq-x`
```

## Change

- `bin/squadrules.py`: the pointer walk (`_pointer_files`) covers `templates/squad/skills/` and, with `--squad-dir`, `<squad>/skills/`.
- `bin/squadrules_cli.py` / `bin/squadskills.py`: L9 over the effective rules (plugin plus overlay).
- The `sq-` name pattern lives in one constant: `squadrules._SKILL` (03) and the folder-name check of 04 share it.
- Warnings, not errors: a skill whose `squad-when` is narrower than the pointing rule's `when:` (it has a key the rule leaves open, or the rule allows a value of that key the skill does not); a skill no rule points at, except one with `squad-roles: none`.

Touched: `bin/squadrules.py`, `bin/squadrules_cli.py`, `bin/squadskills.py`, `tests/test_squadskills.py`.

## AC

- AC1: an unknown `[ID]` in a plugin or squad skill file fails, naming file and line.
- AC2: L9 fails on: no such skill; a role in the rule's `roles:` or `aware:` that the skill does not reach (contract §8 L9); a body without the backticked name. One case takes the `skill:` line from an overlay operation.
- AC3: each warning prints and lint still exits 0.
- AC4: `squad-process lint` on the repo as built passes.
- AC5 (QA blackbox, live, scratch copy): `squad-process lint --squad-dir` applies L9 to a `skill:` set by an overlay `add` and `replace`, and to a plugin rule's `skill:` kept through a `replace` that gives none (03 AC5 seen by a user).

Technical:
- T1: conforms to `architecture.md`.
- T2: touched tests and `grep -rl 'squadrules\|squadskills\|squad-process lint' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
