# Promotion of goal squads-ux (ticket 05)

Source: `$GOAL_DIR/shared/decisions.md` (8 bullets) and `shared/summaries/start-resume.md`; scope squads-pane evidence for 02 and 03.

## Promoted
- Pick lists (numbered, terminal, light read, no subprocess, `squadpick.py`): `docs/adr/0040-pick-lists-squad-command-and-pane-speed.md`; term `Pick list` in `CONTEXT.md`.
- `squad-start --list` and `--squad S` nearest `.claude/squads`, a scope in a goal never a row: ADR 0040.
- `/squad` only inside a squad session, notice and `/squads` pointer in a plain one: ADR 0040.
- /squads speed (measure first; start-up run, `cellWidth` fast path, batched `ls-tree`; wpw 0.527 to 0.384 s, first draw 157 to 186 ms to 38 to 54 ms; no cache file, ADR 0026 stands, its "does nothing until /squads" line refined): ADR 0040.
- Resume watchdog (manual resume only, not an automatic respawn) and the `;` after `squad-watchdog ensure`: already in ADR 0039 (start-resume 01 and 04); term `Resume` in `CONTEXT.md` points to it.
- Lazy resume (`--resume --lazy`, the pane's `Resume lazy`): the `Resume` entry in `CONTEXT.md` (a Lazy respawn of the Manager; `Lazy respawn` already exists).

## Left out
- "No QA and no Token Coach for any scope; Developers sonnet high; the Team Lead stays" (E1): staffing of this goal's run only, not a lasting rule; the process and `scope.md` already hold team choices.
- "hooks/squads fixtures: start-resume may change only the resume-session and resume-lazy entries": a one-off contract exception for two scopes of this goal; both are closed and the fixtures are regenerated (`test_squadtree.py --regen`).
- Not decided, not promoted as decisions: letting `squad-tree` write `.pyc` files and a tree cache file. ADR 0040 records them as open for Chieu.
- ADR 0026 not edited: no no-write rule changed. Its "does nothing until /squads" line is refined in 0040 (for Chieu to see).
- `README.md:46` ("`squad-start` starts none" for the watchdog) is stale after ADR 0039; outside this ticket's `Files:`, so left for a follow-up.
