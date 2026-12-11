# 04 Bring the switch up to date with main

Aim: Fit the account switch to the new main before you merge
Estimate: 45m
Depends on: 03
Status: ready-for-agent
Blocked by: 03

main moved from 7550a23 to acd725d (plugin 0.12.0, scope process-coach) after 124dcdc passed. Git merges both cleanly, but two things clash:

| Clash | On main | On 124dcdc |
|---|---|---|
| Coach role name | `SQUAD_ROLE=process-coach` | `takes_notes` skips only `token-coach` |
| ADR number 0041 | `0041-process-coach.md` | `0041-account-switch-by-respawn.md` |

Unfixed, a Process Coach pane is asked to run `squad-respawn`, which its settings do not allow, so it sits on a permission prompt and is never moved.

## Change
1. New branch from 124dcdc; merge `main` into it (a conflict: resolve it, name it in `## Review`).
2. `takes_notes` in `tools/claude-accounts/bin/cautoswitch` skips `process-coach` and `token-coach` (pins before 0.12.0 still set the old name).
3. Rename our ADR to `docs/adr/0042-account-switch-by-respawn.md`, heading included, and every live reference to it. main's 0041 stays as it is. Evidence of 02 and 03 is history: leave it.
4. The new ADR, `CONTEXT.md` **Switch by respawn**, `HANDOFF.md` and the `cautoswitch` docstring say Process Coach (the glossary now lists Token Coach under _Avoid_).

## AC
- T1: `git merge-base --is-ancestor <sha> HEAD` exits 0 for 0ce844b, 124dcdc and the main sha merged; HANDIN quotes all three.
- T2: a `process-coach` pane and a `token-coach` pane are both resumed, not asked (extend the existing coach test in `tests/test_ca_autoswitch.py`; no new matrix).
- T3: `ls docs/adr | cut -c1-4 | sort | uniq -d` prints nothing that main alone does not print.
- T4: `git grep -n 0041 -- docs CONTEXT.md tools` hits only the Process Coach ADR and its references.
- T5: these pass on the final sha: `tests/test_ca_autoswitch.py`, the other `tests/test_ca_*.py` that read a touched file, and every hit of `grep -rlE 'docs/adr|CONTEXT.md|claude-accounts' tests/`.

No version bump (no plugin file changes against main). Full suite: the suite owner asks, non-blocking.
Files: `tools/claude-accounts/bin/cautoswitch`, `tools/claude-accounts/HANDOFF.md`, `docs/adr/0042-*.md`, `CONTEXT.md`, `tests/test_ca_autoswitch.py`.
Evidence: `.scratch/autoswitch-respawn/issues/04-fit-main/evidence.md`; commit the ticket as `.scratch/autoswitch-respawn/issues/04-fit-main.md`. Copy the ADR to the scope's `evidence/04/`.
