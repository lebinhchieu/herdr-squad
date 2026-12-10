# 03 A rule header can name its skill

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §7; `$SCOPE_DIR/architecture.md` §4 C8
Blocked by: none
Aim: A rule can name the skill that holds its text
Estimate: 1h
Depends on: none
Files: `bin/squadrules.py`, `bin/squadcompose.py`, `tests/test_squadrules.py`

## Problem

A later scope moves rule text into skills, and a rule has no header line that says which skill.

```text
## XX-1 Title
roles: dev
skill: sq-example
```

## Change

- `bin/squadrules.py`: `skill` joins `PLUGIN_ATTRS` and `OVERLAY_ATTRS`; a rule and an effective rule carry it; the attribute check rejects a value that is not one `sq-` name.
- `bin/squadcompose.py`: the effective rule keeps `skill` through overlay `replace` and `add`.
- No rule file gets a `skill:` line here.

Touched: `bin/squadrules.py`, `bin/squadcompose.py`, `tests/test_squadrules.py`.

## AC

- AC1: `squad-process lint --hashes` output is byte-identical on base and branch.
- AC2: adding `skill:` to a rule changes that rule's hash.
- AC3: a rule or overlay operation with `skill: sq-x` lints; a bad name or two names fail.
- AC4: composed text is unchanged for a rule without `skill:`.
- AC5: after an overlay `replace` and `add`, the effective rule carries `skill`.

Technical:
- T1: conforms to `architecture.md`; C8.
- T2: touched tests and `grep -rl 'squadrules\|squadcompose' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped. Exception until 01 is in the branch: `test_windows_safe` fails only the base row for `bin/squad-watchdog` in `base-failures.md`; any other finding is a failure.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
