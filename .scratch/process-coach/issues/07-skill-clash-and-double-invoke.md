# 07 Skill clash warning is unverified; probe skill ran twice

Status: needs-triage
Blocked by: 06
Aim: Warn what really happens with same-named skills
Estimate: 3h
Depends on: 06

## Problem

`squad-spawn` warns that a same-named user or project skill wins, but in the probe the delivered copy loaded; every probe run also invoked the skill twice.

| Case | Warned | Seen |
|---|---|---|
| user-config skill, same name | theirs wins | delivered loaded |
| project `.claude/skills`, same name | theirs wins | not probed |

## Change

- Reproduce first (AC1): scratch squad with `<squad>/skills/sq-probe`; one spawn per case (`SQUAD_SPAWN_USER_CONFIG=1` with a throwaway config dir, and `<cwd>/.claude/skills`). Each copy prints a distinct marker. Never `~/.claude-2`. A throwaway dir has no login: if that case cannot run, it stays "unknown".
- Reword the warning and its comment in `bin/squad-spawn` to what was seen; amend `docs/adr/0038-squad-process-skills.md` (the "wins" line, about line 43).
- **On hold (Manager, until Chieu answers):** the double-invoke half. Build and hand in the clash warning without it.
- Double invoke: time box 1h. Name the cause from the probe's own session; fix only if it is in this repo, else a backlog line.
- The Tech Lead updates contract skills.md 6.5 and 11.

## AC

Business (`tasks/ba-ac.md`): F3, F4 (QA blackbox's "one invocation" applies only when the plugin is the cause).
- AC1: on 01's sha, `evidence.md` has a table: case, path, marker loaded, invocation count, commands; two runs per case.
- AC2: the warning text matches the table; an unprobed case says which copy wins is unknown, never "wins".
- AC3 (on hold with that half): the double invoke has a named cause, or "not found" with what was ruled out.
- AC4: the probe agents are retired (SAFE-3).
- AC5: `test_squad_spawn`, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass; `evidence.md` has `## Changelog lines`.

## Comments
