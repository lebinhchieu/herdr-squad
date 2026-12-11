# 09 Release v41: merge, changelog, version 0.12.0

Status: needs-triage
Blocked by: 03, 04, 07, 08
Aim: One passed branch holding all of the scope
Estimate: 2h
Depends on: 03, 04, 07, 08

## Problem

The sibling branches 03, 04, 07 and 08 are related and unmerged, and v41 has no date or version.

## Change

- Branch from 07's passed sha; merge 03 and 04, and 08 if it is built (held) (`--no-ff`).
- `changelog.md`: gather each ticket's `## Changelog lines` under `## v41 — <date>`, with the deploy and rollback lines of `tasks/plan-tech.md`.
- `.claude-plugin/plugin.json`: 0.12.0.

## AC

Business (`tasks/ba-ac.md`): P2, M13 on this sha.
- AC1: `git merge-base --is-ancestor` exits 0 for each passed sha of 02-08.
- AC2: every ticket's changelog lines are in v41; they say the role is renamed, the alias works through 0.12.x and is removed no earlier than 0.13.0, squad files keep `token-coach` until then (a migration at 0.13.0 or later rewrites those lines before the alias goes), what `upgrade` copies, and the wider mandate.
- AC3: `squad-process lint` passes; `squad-process upgrade --check` on the repo's squads (read-only) is quoted, with no unhandled item.
- AC4: the three byte sizes of ticket 04 are at most the base numbers.
- AC5: touched tests, grep hits of the merged paths, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass. The full `--tz` run is the Tech Lead's (SUITE-1).

## Comments
