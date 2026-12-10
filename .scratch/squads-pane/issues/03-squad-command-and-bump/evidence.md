# Evidence: 03 /squad for the session's squad, and the version bump

sha: SHA_PLACEHOLDER

## Behaviour

Base de0f9bf (02's passed branch; `git merge-base --is-ancestor de0f9bf HEAD` exits 0; `git merge-base --is-ancestor main HEAD` exits 0). No `bin/squad-start`, `squadcommands.py`, `squadpick.py`, fixture or `plugin.pin`/`scope.md`/`_runtime` file changed.

The mod runs for real in `claude plugin test .` (the kit boots the plugin, runs `command.run`, mounts the pane and reads the frame). Four new tests in `hooks/squads/squads.test.tsx`:
- `(pass) /squad: SQUAD_DIR names the squad; the pane is titled Squad: plugin and runs squad-tree --json --squad plugin (AC1)`: last run argv is `python3 .../bin/squad-tree --json --squad plugin`, `ui.open` title `Squad: plugin`, frame has `Squad: plugin` and `g1`.
- `(pass) /squad in a plain session: one notice, no pane, no squad-tree run (AC3)`: one toast with the exact line `/squad works in a squad session. /squads lists every squad.`, `opened == []`, run count unchanged.
- `(pass) /squads after /squad runs squad-tree with no --squad and lists every squad again (AC2, AC4)`: last argv `--json` only, title `Squads`, frame shows `old-flat`.
- `(pass) /squad while a /squads run is out: that run is dropped and one more is read with --squad`: runs are `[--json]` then `[--json --squad plugin]`, frame titled `Squad: plugin` (from review finding 1).
Existing /squads tests unchanged and passing (AC2). `hooks/po-inbox/mod.test.ts`: the three `registered` lists now include `squad` (it is the command list check, AC6).

`claude plugin test .`: 657 pass, 0 fail. `python3 tests/test_po_inbox_mod.py`: OK ("claude plugin test: 657 pass, 0 fail (not skipped)").

Real data, read-only, on this repo: `squad-tree --json --squad plugin` gives squads `['plugin']`, version 1; `squad-tree --json` gives `['accounts', 'board', 'plugin']`.

AC5: `.claude-plugin/plugin.json` says `0.11.10`. `grep -rn '0\.11\.9' . --exclude-dir=.git --exclude-dir=.claude --exclude-dir=.scratch`: two hits, both in the old v40 block of `skills/squad-process-update/changelog.md` (lines 36, 43; allowed). Version-related tests: `tests/test_promotion_0_6_0.py` 3 OK, `tests/test_squad_start.py` 49 OK, `tests/test_old_language_inventory.py` OK, `tests/test_processlint.py` OK, `tests/test_squad_spawn.py` OK, `tests/test_squad_watchdog.py` exit 0.
Changelog: one `## v42` block above v41 (T9: goal squads-ux in one entry: manual resume watchdog, `--resume --lazy`, `Resume lazy`, pick lists and `--list`, `/squads` speed, `/squad`), lines taken from `$GOAL_DIR/shared/summaries/start-resume.md`, start-resume's 02 ticket and my 02 evidence. README row for `/squads` now names `/squad`.

AC6: `/squad` registered with description "List this session's squad: goals, scopes, next step" next to `/squads`; README is the command list text.

SQ-10 trio: `tests/test_windows_safe.py` 14 OK, `tests/test_utf8_helpers.py` 14 OK, `tests/test_instructions.py` 16 OK. `tests/test_squadtree.py` 16 OK. No test newly skipped or removed. No full suite (asked later via the Manager).

Not done here, by DECISION 03 (Team Lead): `hooks/squads/fixtures.ts` sync, `squads.test.tsx:87` c1 to c3 and `pane-text:14` need start-resume's resume-lazy rows (only on 1865f64; merging it into this branch was denied by the auto-mode classifier). They move to ticket 04.

## Review

Fresh sonnet/high subagent on `de0f9bf..4432e71`; it ran `claude plugin test .` (656 pass). Findings and what I did:
- Race: a `/squads` run out while `/squad` opens (the old run's tree written under the new title, and `openPane`'s own refresh skipped because a run is pending): fixed. `openPane` sets `run.isSwitched` after the ui update (only when the squad changed); the pending run drops its answer (tree or error) and reads again, up to 3 reads. New test above. `openPane` also clears the error on a switch.
- A failed run of the old squad showing its error in the new view: fixed by the same drop.
- Empty `/squad` result says "No squads here. Start one with /squad:squad-init": not changed (cosmetic, only when SQUAD_DIR names a missing squad); for the Team Lead.
- `--squad <name>` with a name starting with `-`: not changed (AC1 fixes the argv as two items; names come from `squad-spawn`).
- Title unsanitized: now `line(ui.squad)`.
- `not.toContain('old-flat')` in the AC1 test checks the fixture, not the filter (the stub ignores argv); the argv and title assertions are the real checks, and the filter itself is `squad-tree`'s (its own tests).
Confirmed by the reviewer: SQUAD_DIR parsing (trailing slash, backslashes), shape key `squads-ui-2` falls back to FRESH_UI, no throw path, command registered with the same `.catch`.

My check of the diff (`git diff --stat de0f9bf..HEAD`): .claude-plugin/plugin.json, README.md, hooks/po-inbox/mod.test.ts, hooks/squads/{actions.ts,register.tsx,squads.test.tsx,testkit.ts,ui.tsx}, skills/squad-process-update/changelog.md, types/index.d.ts, this evidence. No fixture, no cache file, no write.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `squads.test.tsx` "/squad: SQUAD_DIR names the squad ..." pass; live `squad-tree --json --squad plugin` gives `['plugin']` | - | - |
| AC2 | existing /squads tests unchanged pass; "/squads after /squad" last argv `--json` | - | - |
| AC3 | "/squad in a plain session" one toast, no pane, runs unchanged | - | - |
| AC4 | "/squads after /squad" frame shows `old-flat`, title `Squads` | - | - |
| AC5 | plugin.json 0.11.10; grep 0.11.9 only old v40 block; test_promotion_0_6_0, test_squad_start, test_old_language_inventory, test_processlint OK | - | - |
| AC6 | `claude plugin test .` 657 pass; `tests/test_po_inbox_mod.py` OK; README names `/squad` | - | - |
