# 03 Copy each squad's Coach settings file to the new name

Status: needs-triage
Blocked by: 02
Aim: Migrate the Coach settings file at upgrade
Estimate: 1.5h
Depends on: 02

## Problem

Squads hold `settings/token-coach.local.json` (their Coach allow list); old-pinned scopes read only that name.

```diagram
upgrade --check   lists the copy
▼
upgrade --apply --yes
▼
process-coach.local.json   (new, copy)
token-coach.local.json     (kept)
```

## Change

- `bin/squadupgrade.py`: `--check` reports the pending copy; `--apply --yes` copies it, adds a log row. When the pin is already current, the copy still runs. Only when the target plugin has `settings/process-coach.json`.
- No overlay or skill line is rewritten (ADR 0039).
- `skills/squad-process-update/SKILL.md` and `## Changelog lines`: name the copy; through 0.12.x an edit goes into both settings files (new pins read the new one, old pins the old one), and squad files keep `token-coach`.

## AC

Business (`tasks/ba-ac.md`): R6 (as revised: copy; overlay and skill lines untouched).
- AC1: only the old file: `--check` names the copy and writes nothing; `--apply --yes` leaves both files byte-identical and a `process-log.md` row; a second `--apply` reports no change.
- AC2: both files present: neither is written; when their bytes differ, `--check` and `--apply` exit 0, name both and say `process-coach.local.json` wins.
- AC3: `--apply` without `--yes` writes nothing (as today).
- AC4: a squad with no old file is unchanged.
- AC5: an overlay op and a squad skill naming `token-coach` are byte-identical after `--apply`.
- AC6: touched tests, `grep -rl 'squadupgrade\|squad-process upgrade' tests/` hits, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass; `evidence.md` has `## Changelog lines`.

## Comments
