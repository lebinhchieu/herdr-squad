# Evidence: 23 Record the team switch in the project docs

## Behaviour

Base a8a542ca (03 passed). Code commit 37093bed. Promotion task, docs only: no code or test file changed. `promote.md` is `/home/chieule/workspace/squad/.claude/squads/plugin/scopes/team-switch/promote.md`.

| promote.md item | Where it went | Check |
|---|---|---|
| ADR 0043 `0043-team-switch-and-hold.md` | `docs/adr/0043-team-switch-and-hold.md`: text of `promote.md` with one change after review: the spawn bullet says a respawn of a name the hold does not list goes on (as `bin/squadhold.py` does) | a `git ls-tree --name-only <ref> docs/adr/` over all 407 local and remote refs finds 0043 only on this branch (after the commit); base a8a542ca has none; main's last ADR is 0042 |
| Glossary **Hold** | `CONTEXT.md`, before **Watchdog** | text of `promote.md`, **Home** bolded; after review the clause reads "the watchdog nudges and respawns no agent and no new agent is spawned" (the sleep pass and `cautoswitch` still prompt) |
| Glossary **Team move** | `CONTEXT.md`, after **Hold** | same |
| (added) Relationships line | `CONTEXT.md`, Relationships: a Team move puts the Homes under a Hold; Sleep-when-idle uses the same Hold (ADR 0043) | one line using the new terms |
| Drafted tickets | 03, 18, 19, 20, 21, 22 and 24 are already at `.scratch/plugin-followups/issues/` (each committed by its Developer); nothing left to copy | `ls` of the folder |
| Ticket status | the seven tickets of this scope: `Status: ready-for-agent` to `Status: done` (the repo's `Status: done` as in `.scratch/tmp-scratch/issues/01-*.md`) | `grep -n '^Status' .scratch/plugin-followups/issues/{03,18,19,20,21,22,24}-*.md` |

`promote.md` claims against the code on this branch: hold file 15 minutes refreshed each pass (`until` = now + a 900 s constant (`SLEEP_HOLD_S`, `HOLD_TTL`) in `bin/squad-watchdog` and `cautoswitch`), sleep notes limit 600 s (`SQUAD_WATCHDOG_SLEEP_NOTES_S`), found agents need name and session to match a roster row (`bin/squad-watchdog` `squad_agents`, docstring "The name too"). All hold.

Tests: SQ-10 trio OK (test_windows_safe 14, test_utf8_helpers 14, test_instructions 16). No test file names `CONTEXT.md` or `docs/adr`. Also OK: test_squadtickets (6), test_squadtask (22), test_architect_handoff (11). Full suite, promotion form (Chieu said yes, Team Lead's DECISION 23): `PYTHONDONTWRITEBYTECODE=1 python3 tests/run_suite.py --receipt $SCOPE_DIR/evidence/23 --tz`, background, stdin closed, `claude` on PATH, started after the commit, never restarted, no bare test run during it. Receipt: `/home/chieule/workspace/squad/.claude/squads/plugin/scopes/team-switch/evidence/23/suite-default.txt`, first line `sha c3ae087fd3a77d906b23b13853cc77e9823a3b67 clean=yes`. Result: **2272 tests OK, 107 files OK, none failed.** (The first run, on 5a96e71f, had one failure, `test_squadinbox` `test_no_pyc`, caused by `.pyc` files my own bare test runs left in the worktree; that receipt is replaced by this one.) The code, docs and ticket content did not change between 5a96e71f and c3ae087f except this ticket file and the evidence.

## Review

Fresh sonnet/high subagent on 37093bed: no blocker. ADR 0043 equals `promote.md` word for word; every claim of it holds in the code (900 s refreshed, 600 s, name and session match, idle first) except two precisions. Findings and what was done:

1. "`squad-spawn` starts no agent" is overbroad (a respawn of a name no hold lists passes; the sleep hold has `names: []`): fixed in the ADR, one clause.
2. **Hold** said no agent is "prompted" while the sleep pass and `cautoswitch` prompt during it: fixed, the term now names the watchdog's nudges and respawns.
3. Relationships line: "Homes" form and "or been resumed" (a resumed member also ends the hold): fixed.
4. Evidence said "verbatim" and "now + 900": fixed.
5. **Team move** could be read as a **Team** (a scope's roles): kept, the text is the Tech Lead's confirmed one and says "squad agent of a herdr workspace".
6. ADR has no Context or Consequences section (0042 has): kept, the confirmed text; the ADRs are not uniform (0041 uses a bold Decision line).
7. No `23-promotion.md` ticket file: none was drafted (`plan-tech.md` lists none); the task file `tasks/23.md` is the task's record, this folder holds the evidence.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| ADR 0043 | `git ls-tree` over all refs: 0043 only on this branch | - | - |
| CONTEXT.md terms | `grep -c '^\*\*Hold\*\*:' CONTEXT.md` 1 and `grep -c '^\*\*Team move\*\*:' CONTEXT.md` 1 | - | - |
| Tickets done | `grep -n '^Status' ...` all seven `done` | - | - |
