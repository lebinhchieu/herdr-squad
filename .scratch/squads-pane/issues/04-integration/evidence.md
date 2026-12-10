# Evidence: 04 Integrate start-resume into squads-pane

sha: 42a0c09

## Behaviour

Base f48bbd0 (squads-pane 03's passed branch). `git merge --no-ff squad/plugin/start-resume/plugin-dev-startres-4` (1865f64) gave merge commit a92c95c with no conflict: git merged `tests/test_squadtree.py` and both `tree*.json` fixtures by itself. Then `python3 tests/test_squadtree.py --regen` left no diff (AC4): the merged fixtures already hold `resume`, `resume-lazy`, `resume-session` (4 of each in `tree.json`) next to the squads-pane entries. One extra commit 3c945dc (T3): `hooks/squads/pane-text --sync-fixtures` rewrote `hooks/squads/fixtures.ts`; `squads.test.tsx` presses `c3:board:head` (was `c1`); the `hooks/squads/pane-text` docstring now says Resume c0, Resume lazy c1, Resume session c2, Board c3 (squad detail: Board c1).

**AC1** (`git merge-base --is-ancestor <sha> HEAD`, exit 0 each): start-resume 5263dff, 3c1e1d3, f438db2, 1865f64; squads-pane f88e871 (01), 54fea6b (02), bde1a0b (03), f48bbd0 (03 evidence sha).

**AC2** `git diff --name-only f48bbd0..HEAD` outside `.scratch/`: README.md, bin/squad-spawn, bin/squad-start, bin/squad-watchdog, bin/squadcommands.py, bin/squadpick.py, two ADRs (0026, 0039), skills/squad-start/SKILL.md, templates/squad/process/starting.md, tests/test_squad_start.py, test_squadcommands.py, test_squadpick.py, test_squadtree.py (start-resume files), plus the two fixtures (regenerated, both sides kept) and the T3 files `hooks/squads/fixtures.ts`, `pane-text`, `squads.test.tsx`. No squads-pane file (`squadtickets.py`, `squadboard_git.py`, `actions.ts`, `ui.tsx`, `register.tsx`, `po-inbox/*`, `plugin.json`, changelog) changed.

**AC3 and T1**, targeted run only (Chieu's answer E2 (b): no `--tz` full suite; touched files plus `grep -rl` hits over `tests/`). Each file run once on 3c945dc, all `OK`, none skipped:
- `claude plugin test .`: 657 pass, 0 fail (the `hooks/squads` tests, with the c3 press); `python3 tests/test_po_inbox_mod.py` OK.
- test_squadtree 16, test_squadcommands 9, test_squad_start 60, test_squadpick 4.
- SQ-10: test_windows_safe 14, test_utf8_helpers 14, test_instructions 16.
- grep hits of `squad-spawn|squad-watchdog|starting.md|SKILL.md|squad-start|squadcommands|squadpick`: test_squad_spawn 133, test_squad_watchdog 123 (`cd tests && python3 -m unittest test_squad_watchdog`; the file has no `__main__`), test_templates 8, test_processlint 31, test_promotion_0_6_0 3, test_squadupgrade 41, test_rules_contract 17, test_rules_wording 31, test_squadskills 19, test_winlaunch 9, test_session_lookup 16, test_squad_respawn 35, test_squadrules 49, test_squadruntime 74, test_squadsettings 25, test_squadtask 22, test_crlf_squad_files 6, test_squadboard_git 8, test_squadtickets 6, test_old_language_inventory 2.

**AC5** command ids agree: `bin/squadcommands.py` `COMMANDS` has `resume`, `resume-lazy`, `resume-session`; `tree.json` has each of the three 4 times; the fixture text `squad-start --resume g1 --squad plugin --lazy` matches `bin/squad-start --resume squads-ux --squad plugin --lazy --dry-run` ("would run: .../squad-spawn manager plugin-mgr-squads-ux --goal squads-ux --lazy"). `bin/squad-start --list` prints the numbered homes (live run in this repo: 5 rows). The full `--tz` run is not done; it waits for Chieu's yes.

## Review

Fresh sonnet/high subagent on `f48bbd0..3c945dc` (merge a92c95c and T3). It compared both sides of the merge, the command order in both fixtures, the Board key, ADR numbers, the version, and re-ran `--regen`. No finding breaks an AC. Findings and what I did:
- Merge completeness: `git diff f48bbd0 a92c95c` shows only start-resume files; `git diff 1865f64 a92c95c` only squads-pane files. README.md is the only file both sides changed and holds all three edits (`/squad` row, `--resume [NAME]`/`--lazy`/`--list` text and row). Nothing missing.
- Board key: goal/scope detail Board is c3, squad detail c1; `squads.test.tsx:100` and `tests/test_squadtree.py:114` agree; `fixtures.ts` in sync (re-sync gives no diff). Follow-up, low: the `pane-text` docstring said "a goal or scope detail starts with Resume", false for a done scope (`docs`: Board is c0). Fixed: it now says "an open goal or scope detail".
- Stale c-numbers only in archived `.scratch/_done/squads-mod/.../evidence.md:5,84`: left (history).
- ADR 0039 unique; `plugin.json` 0.11.10 matches the top changelog entry v42 (covers both scopes).
- `--regen` leaves no diff; the only untracked file was the 04 ticket copy, committed with the evidence.

No QA is on the team (Chieu): this Behaviour and Review are the checks. Full `--tz` suite not run (E2 (b), targeted tests only).
