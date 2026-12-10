# Evidence: 05 Promote the goal's decisions to the project docs

sha: (see HANDIN)

## Behaviour

Docs only; no code changed. Base 97dc946 (04's passed branch): `git merge-base --is-ancestor 97dc946 HEAD` exit 0. Files: `docs/adr/0040-pick-lists-squad-command-and-pane-speed.md` (new), `CONTEXT.md` (two entries, `Resume` and `Pick list`, and one sentence on `/squad` in `Squads pane`; `Lazy respawn` already existed), `.scratch/squads-pane/promote.md` (new). The `/domain-modeling` skill was loaded and its rules followed (ADR only for a hard-to-reverse, surprising, traded-off choice; glossary has no implementation detail beyond the repo's own style).

**AC1** ADR 0040 names 0026 and 0039 and states every decision of `decisions.md` that 0039 does not hold: pick lists, `--list` and `--squad` nearest folder, `/squad` in a squad session only, `/squads` speed with the measured numbers (0.527 to 0.384 s, first draw 157 to 186 to 38 to 54 ms). Contradictions: ADR 0026's no-write and one-process rules stand (02 built no cache file; the session-start run writes two atoms, no file); one 0026 consequence line ("does nothing until /squads") is refined and the header says it amends that line. The status line is the one the ticket gave (accepted, Chieu, 2026-12-10, away: E1).

**AC2** `grep -c '^- ' decisions.md` = 8. Mapping in `promote.md`: bullet 1 (E1 staffing) left out with a reason; 2 and 8 in ADR 0039 (and `Resume`); 3 and 7 in ADR 0040 (`Pick list`); 4 in ADR 0040 (`Squads pane`); 5 in ADR 0040; 6 (fixtures exception) left out with a reason.

**AC3 / T1** `grep -rl 'docs/adr\|CONTEXT.md' tests/` hits only `tests/fixtures/board/t28/04.md` (a fixture, not a reader). Run after the final edit: `test_instructions.py` 16 OK, `test_windows_safe.py` 14 OK, `test_utf8_helpers.py` 14 OK (SQ-10 trio), `test_squadpick.py` 4 OK, `test_old_language_inventory.py` 2 OK, `test_sizes.py` 8 OK. No test skipped, none removed. No full suite (asked through the Manager).

## Review

Fresh sonnet/high subagent on the uncommitted diff, checking claims against `bin/squadpick.py`, `bin/squad-start`, `hooks/squads/`, `core.ts`, `squadboard_git.py` and the 02/03 evidence. Fixed:
- Pick list scope: only with several squads and no `--squad`/`SQUAD_DIR` (one squad is taken silently); "squad first, then goal" is for `--resume` without a name.
- Pick rows are kind, name, last touched, one-line brief, open homes only (ADR and `Pick list`; "open or done" was wrong).
- `--squad` text: nearest folder that holds a squad (else the git root's), never another repo; dropped the wrong "as 0020"; `SQUAD_DIR` wins over `--squad`.
- First-draw 38 to 54 ms holds only when the start run has ended.
- Header says "Amends one consequence line of 0026".
- `Resume` entry: `--resume` starts a new session, the `Resume session` text continues the old one; names `Resume lazy`.
- `Squads pane` entry gets the `/squad` sentence.
Not changed, for Chieu / Team Lead: (1) the Status line keeps the ticket's "accepted (Chieu, 2026-12-10, away: E1)": E1 does not name this ADR, so Chieu may want to confirm it at check-in; (2) `README.md:46` says `squad-start` starts no watchdog, stale since 0039; outside this ticket's `Files:`.
Confirmed by the reviewer: no contradiction with 0026, 0039, 0020; numbers match their sources; all 8 bullets covered.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | ADR 0040 read against code by the review; names 0026, 0039 | - | - |
| AC2 | 8 bullets of decisions.md mapped in `promote.md` | - | - |
| AC3 | SQ-10 trio 16/14/14 OK, `test_squadpick`, `test_old_language_inventory`, `test_sizes` OK | - | - |
