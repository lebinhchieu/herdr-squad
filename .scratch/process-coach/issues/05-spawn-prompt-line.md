# 05 Spawn prompt must not forbid data files

Status: needs-triage
Blocked by: 02
Aim: Roles read the data files their rules name
Estimate: 2.5h
Depends on: 02

## Problem

The first prompt ends "read no other process file", so roles skip squad data files their rules name.

before:
```
Your process rules are attached to this session (<path>); read no other process file.
```
after (meaning; Developer picks the words):
```
... attached to this session (<path>); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name.
```

## Change

- Reproduce first (AC1).
- `bin/squad-spawn` (both prompt lines), `bin/squad-lazy-hook`; the same sentence in all three.
- Name why auto mode denied `cat $SQUAD_DIR/base-failures.md`.

## AC

Business (`tasks/ba-ac.md`): F1.
- AC1: before any code change, on 01's sha: a live probe with the old line, `cat $SQUAD_DIR/base-failures.md`; command, result and cause (or "not reproduced") in `evidence.md`.
- AC2: composed, legacy and lazy-respawn briefings carry the same new sentence; `git grep 'read no other process file' -- bin tests` is empty.
- AC3: the same probe with the new line runs without prompt or denial; if a denial stays, `evidence.md` names the cause.
- AC4: `test_squad_spawn`, `test_squadruntime`, `test_lazy_hook`, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass; `evidence.md` has `## Changelog lines`.

## Comments
