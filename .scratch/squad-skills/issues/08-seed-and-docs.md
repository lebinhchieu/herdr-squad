# 08 Seed the squad skill folder and document it

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §2, §9; `$SCOPE_DIR/architecture.md` §1
Blocked by: 01
Aim: New squads get a skills folder; update docs name it
Estimate: 1h
Depends on: 01
Files: `bin/squadscaffold.py`, `skills/squad-init/SKILL.md`, `skills/squad-process-update/SKILL.md`, `skills/squad-process-update/changelog.md`, `tests/test_squadscaffold.py`

## Problem

A new squad has no place that shows where a skill override goes, and the upgrade instructions do not mention skills.

## Change

- `bin/squadscaffold.py` `scaffold()`: seed `skills/README.md` with `put` (never overwrites). The text says: folder name `sq-`, the keys of contract §3, how to drop a plugin skill.
- `skills/squad-init/SKILL.md`: add the file to what scaffold creates, and `skills/` to the committed (durable) squad files.
- `skills/squad-process-update/SKILL.md`: the Skills part of check and apply (`keep` / `take`, per ticket 07) and the skill copies in upstream.
- `skills/squad-process-update/changelog.md`: open `## v40 — unreleased` at the top with this scope's lines (`added:` / `changed:`, each with its why), covering what tickets 01-07 ship. No version number changes: process-coach's last plugin ticket sets version and date (SQ-5).
- An existing squad needs no migration.

Touched: `bin/squadscaffold.py`, `skills/squad-init/SKILL.md`, `skills/squad-process-update/SKILL.md`, `skills/squad-process-update/changelog.md`, `tests/test_squadscaffold.py`.

## AC

- AC1: scaffold creates `skills/README.md`; a second run leaves an edited one alone.
- AC2: `squad-process lint --squad-dir` on a scaffolded squad passes (verified in 06 AC6; this branch has no skill lint).
- AC3: the update skill names both choices and exit 3 for skill rows, matching contract §9; `squad-init` lists `skills/README.md` among the created files and `skills/` among the committed ones.
- AC4: the changelog's top section is `## v40 — unreleased`, names the skill folder, spawn delivery, the `skills` subcommand, the `skill:` header, the skill lint and the upgrade rows, each with a why; `plugin.json`, the changelog's older sections and `README.md` keep their versions.

Technical:
- T1: conforms to `architecture.md`.
- T2: touched tests and `grep -rl 'squadscaffold\|squad-init\|squad-process-update' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
