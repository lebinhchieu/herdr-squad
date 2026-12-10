# 02 Rename Token Coach to Process Coach, old pins kept working

Status: needs-triage
Blocked by: 01
Aim: Rename the role without breaking old-pinned squads
Estimate: 5h
Depends on: 01

## Problem

The role is called Token Coach; squads and scopes on older pins only know `token-coach`.

| Plugin root of the spawn | Name used |
|---|---|
| has `agents/process-coach.md` | `process-coach` |
| older (only `token-coach.md`) | `token-coach` |

## Change

Design: `docs/adr/0039-process-coach.md` (commit the draft `adr-0039-process-coach.md`).
- `git mv agents/token-coach.md agents/process-coach.md` (title "Process Coach"); `git mv templates/squad/settings/token-coach.json process-coach.json`.
- `bin/squadrules.py`: `ROLE_ALIASES = {"token-coach": "process-coach"}` and one `canon()`; `ROLES`, `IMPLICIT_ROLES` hold the new name; `_roles()` returns canon names. `squadrules_cli` (compose, skills, phase, team, who) and the `squad-roles` split in `squadskills` canon too.
- `bin/squad-spawn`: accept both names; after the runtime is resolved and before compose, set `role` to the root's name (file `agents/process-coach.md` in the dir `--plugin-dir` gets); `token-coach` typed on a new root prints one notice ("use process-coach; token-coach is removed no earlier than 0.13.0"); model lines in `scope.md` (both names); coach-phase print.
- `bin/squadsettings.py`: fall back to the other name's `<role>.local.json`.
- `bin/squadreport_rollup.py`: group both names as `process-coach`.
- `squad-respawn`, `squad-retire`, `squad-spawn` guards: both names. `squadlabel`: both show "Process Coach". `squad-start` if it reads role names.
- Texts: rules (`iterations.md`, `files.md`, `safety.md`, `closing.md`, `spawning.md`, `sizes.md`, `starting.md`), `agents/manager.md`, `agents/team-lead.md`, the card, `CONTEXT.md`. In rule bodies write "the Coach"; full name only in commands and `roles:`.
- Not here: what the Coach does (04), settings copy at upgrade (03), the changelog (09).

## AC

Business (`tasks/ba-ac.md`): R1, R2, R3, R4, R5, R7, R8, R9.
- R7 older pin: Given a squad or open scope pinned to 0.11.8 `c8ea7a8` and this code running, when `squad-spawn process-coach <name> --scope s` or `squad-spawn token-coach ...` runs, then exit 0, `--agent squad:token-coach` with `--plugin-dir` at that pin's runtime, a rules file from that pin holding ITER-7, and the squad's `token-coach.local.json` settings (else that pin's template); the roster and the JSON record `token-coach` (the old Team Lead guards know only that name; this replaces the last sentence of BA's R7 older-pin line). A Manager session running the old `squad-spawn` itself is unchanged.

Technical:
- AC1: `git grep -n -i -E 'token.?coach' -- agents bin templates CONTEXT.md` lists only the alias table, guard lines, label entry, notice, fallback and one card line on the name to write in overlay and skill roles; `evidence.md` quotes it.
- AC2: new pin, `--dry-run`: both names show `--agent squad:process-coach`; only `token-coach` prints the notice.
- AC3: the R7 older-pin case as a test (old root from an archive of c8ea7a8 or a fixture).
- AC4: `squad-process compose` for every role of `ROLES` against the 0.11.8 runtime exits 0.
- AC5: an overlay `add` op and a squad skill with `token-coach` in `roles:` / `squad-roles` reach `process-coach`, and `squad-process lint` passes.
- AC6: with `SQUAD_ROLE=team-lead`, spawn, respawn and retire of a Coach exit 2 under both names, including a roster row with role `token-coach`; without it, respawn and retire work on both rows.
- AC7: with only `settings/token-coach.local.json`, a `process-coach` spawn's effective settings hold its allow entries.
- AC8: a `scope.md` line `model token-coach: sonnet low` sets the Coach's model.
- AC9: `test_dev_rules_size` passes with no limit raised; `evidence.md` gives composed Manager, goal Manager and Coach bytes before and after (command in ticket 04).
- AC11: through 0.12.x `squad-process lint` warns (exit unchanged) when an overlay or squad skill names `process-coach`: older pins ignore or refuse it; write `token-coach`. The plugin's own rules and skills are not warned.
- AC10: touched tests, every `grep -rl 'token-coach\|token_coach\|Token Coach' tests/` hit, `test_windows_safe`, `test_utf8_helpers`, `test_instructions`, `squad-process lint` pass; `evidence.md` has `## Changelog lines`.

## Comments
