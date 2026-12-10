# 04 Lint checks the skill folders

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §8 L1-L7, L10; `$SCOPE_DIR/architecture.md`
Blocked by: 01
Aim: Lint rejects a broken or oversized process skill
Estimate: 2h
Depends on: 01
Files: `bin/squadskills.py`, `bin/squadrules_cli.py`, `tests/test_squadskills.py`

## Problem

Claude Code ignores unknown frontmatter keys, so a typo in `squad-roles` delivers nothing and says nothing. Every description also sits in context on every request.

| Check | Fails on |
|---|---|
| L1, L2 | no frontmatter, bad folder name |
| L3 | description missing, multi-line, > 300 B |
| L4-L6 | disabled invocation, bad `squad-*` |
| L7, L10 | duplicate name; stale, clash, orphan |

## Change

- `bin/squadskills.py`: a lint helper returning error lines; the 300 B limit is one named constant.
- `bin/squadrules_cli.py` `cmd_lint`: runs it on the plugin skill set, and on `<squad>/skills/` with `--squad-dir` (calling it from `squadrules.lint` would import in a circle). It runs also when there are no rule errors to print.
- L3 counts UTF-8 bytes of `description` plus `when_to_use`, surrounding quotes stripped. A `|` or `>` value or an indented continuation line is an error.
- L4 covers process-skill folders only: the plugin's `skills/squad-process-update` uses `disable-model-invocation: true` and must keep passing.
- The skill body gets the rule writing checks on prose paragraphs, not code blocks.

Touched: `bin/squadskills.py`, `bin/squadrules_cli.py`, `tests/test_squadskills.py`.

## AC

- AC1: 300 B passes; 301 B fails, naming the skill and the byte count. The count is bytes (one non-ASCII case).
- AC2: a missing, empty or multi-line `description` or `when_to_use` fails.
- AC3: each of L1, L2, L4, L5, L6, L7 and L10 fails with the skill name (one case each).
- AC4: `squad-process lint` on the repo as built passes.
- AC5: a writing-check violation in skill prose fails; the same text in a code block passes.

Technical:
- T1: conforms to `architecture.md`; C3.
- T2: touched tests and `grep -rl 'squadskills\|squad-process lint\|squadrules_cli' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
