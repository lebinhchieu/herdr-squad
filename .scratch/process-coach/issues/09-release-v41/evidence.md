# Evidence 09: release v43 (ticket title: v41), version 0.12.0
sha: bfa57a7
## Behaviour
Code sha 03517ab. Branch of ticket 07's tip 144e053, then `--no-ff` merges of 03, 04, 08 and `main` 7550a23 (plugin 0.11.10, Manager FINAL). No merge had a conflict.

- Rulings after the ticket: changelog block is `## v43 — 2026-12-11`, above v42, and no v41 block remains (Tech Lead FINAL 09; read AC2's and P2's "v41" as v43). Our ADR is now `docs/adr/0041-process-coach.md` and our code and test references say ADR 0041; `ADR 0039` left in the tree is main's watchdog ADR. The resume sentence in START line 1 of the Manager rules is shortened (Tech Lead FINAL 09, option A).
- AC1: `git merge-base --is-ancestor <sha> HEAD` exits 0 for 77742be, 3546fea, 6d13d92, 86a2679, d416db2, 49b8f23, 4556eb6 and main 7550a23.
- AC2 / P2: `plugin.json` 0.12.0; v43 holds the lines of 02 to 07 (08 has none), the alias window, the 0.13.0 migration of squad files, what `upgrade` copies, the wider mandate, deploy and rollback.
- AC3: `bin/squad-process lint` exit 0. `bin/squad-process upgrade --check --plugin-root <worktree> --squad-dir <squad>` (read-only), each exit 0, "nothing needs a decision":

| Squad | Pin | Overlay | Settings line |
|---|---|---|---|
| accounts | 0.7.6 | 0 operations | copy `token-coach.local.json` to `process-coach.local.json` |
| board | 0.6.7 | 4 unaffected, 0 need a decision | same |
| plugin | 0.11.8 | 22 unaffected, 0 need a decision | same |

`upgrade` also prints `review (not blocking)` lines (overlay rules whose topic the plugin touched; none needs a decision):
- accounts: none.
- board: SQ-5, SQ-7 and SQ-9 (topic cost), each against COST-2, 3, 5, 6b, 8, 10b, 13b (changed) and COST-8b, 15, 16 (added): 30 lines. Its pin is 0.6.7.
- plugin: SQ-21 (START-17 changed), SQ-22 (SPAWN-2b and SPAWN-9 changed): 3 lines, from this scope's rename.

- AC4 / M13: composed bytes, fixture and command of ticket 04, `--plugin-root` the worktree. After the `main` merge the two Manager sizes were 85 B over; the shorter resume sentence fixed it.

| Role | Home | Base (01) | After main merge | Now |
|---|---|---|---|---|
| manager | scopes/s | 48,527 | 48,612 | 48,486 |
| manager | goals/g | 55,962 | 56,047 | 55,921 |
| process-coach | scopes/s | 4,936 | 4,894 | 4,894 |

- AC5 and SQ-10: `cd tests && python3 -m unittest <47 files>` on 03517ab: 1119 tests OK, none skipped; `claude plugin test` inside it 657 pass, 0 fail. The 47 files hold `test_windows_safe`, `test_utf8_helpers`, `test_instructions`, `test_dev_rules_size`, and the tests and `grep` hits of the paths merged on top of 07's tip. They do not hold `test_architect_handoff`, `test_lazy_hook`, `test_model_effort_settings` and `test_squad_path_guard`, touched earlier in the scope; QA whitebox ran 58 files including those four on this code: 1322 OK, none skipped.
  test_coach_alias test_crlf_squad_files test_dev_rules_size test_hooks_json test_instructions test_old_language_inventory test_po_inbox_mod test_promotion_0_6_0 test_qab_optional test_rules_contract test_rules_wording test_session_lookup test_sizes test_small_files_equivalence test_squadboard_active test_squadboard_git test_squadboard_list test_squadboard_server test_squadboard_tasks test_squadcommands test_squadcompose test_squad_log_message test_squad_manager_guard test_squadpick test_squadplan test_squad_respawn test_squadrules test_squadruntime test_squadscaffold test_squadsettings test_squadskills test_squad_spawn test_squad_start test_squadtask test_squadtickets test_squadtree test_squadupgrade test_squad_usage test_squad_watchdog test_team_cli test_team_duties test_team_lead_perms test_team_models test_templates test_utf8_helpers test_windows_safe test_winlaunch
- ACF: Full suite (Tech Lead, Chieu's yes E7), `tests/run_suite.py --receipt ... --tz`, detached checkout of bfa57a7a9ecb024c6cc4e2fc648cd9594e20d149 clean=yes: 106 files, 2229 tests, OK in 209 s, none skipped; time pass: no time files (TZ_FILES empty). Receipts: scopes/process-coach/evidence/09/suite-default.txt, suite-tz.txt.
- Also done: ticket 05's evidence now holds both QA reviews and its AC3 line quotes their live probes.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `git merge-base --is-ancestor`: 8 shas exit 0 | `git merge-base --is-ancestor <sha> 074220e` for 9 shas: exit 0 | - (not mine) |
| AC2 | v43 block read against each `## Changelog lines` | `git diff 7550a23 03517ab -- skills/squad-process-update/changelog.md` | pass: v43 block read; upgrade check/apply on a scratch squad |
| AC3 | `squad-process lint` 0; `upgrade --check` on 3 squads, 0 need a decision | `squad-process lint`; `squad-process upgrade --check` on 3 squads: exit 0 | - (not mine) |
| AC4 | compose: 48,486 / 55,921 / 4,894 | `squad-process compose`, `wc -c`: 48,486 / 55,921 / 4,894 | pass: compose 939ab55 vs 074220e (see M13) |
| AC5 | 47 files, 1119 tests OK, none skipped | `cd tests && python3 -m unittest <58 files>`: 1322 OK, 0 skipped | - (not mine) |
| P2 | `plugin.json` 0.12.0; heading `## v43 — 2026-12-11` | `grep version .claude-plugin/plugin.json`; `git grep -n v41 03517ab` | pass: plugin.json 0.12.0; heading v43 (TL ruling) |
| M13 | same compose run as AC4 | `squad-process compose`, `wc -c`, same run as AC4 | pass: 48,518 / 55,921 / 4,926, all below base |
| ACF | - (Tech Lead's run) | - (Tech Lead run) | - (Tech Lead's run) |

## QA whitebox

### QA whitebox, ticket 09, sha 074220e (code 03517ab): PASS

Checked in a detached worktree at 074220e. 074220e and the later 5789db5 (a descendant) change only 09's `evidence.md` over 03517ab; the upgrade review lines 5789db5 adds match my `upgrade --check` output.

#### Checks

| AC | What I ran | Result |
|---|---|---|
| AC1 | `git merge-base --is-ancestor` for 1c283cd, 77742be, 3546fea, 6d13d92, 86a2679, d416db2, 49b8f23, 4556eb6, 7550a23 | all exit 0 |
| AC2, P2 | v43 block against each ticket's `## Changelog lines`; changed rule ids compared by script between 7550a23 and 03517ab | all lines there; the 21 listed ids match exactly; v42 block untouched; no v41 left |
| AC3 | `squad-process lint`; `upgrade --check` on accounts, board, plugin | exit 0; nothing needs a decision |
| AC4, M13 | compose with ticket 04's fixture, `--plugin-root` the worktree | 48,486 / 55,921 / 4,894; base 48,527 / 55,962 / 4,936 |
| AC5 | `cd tests && python3 -m unittest <58 files>`: touched tests, basename grep hits, the Developer's 47 | 1322 tests OK, none skipped; plugin test 657 pass |
| Merges | `git show --remerge-diff` on f007303, 962f88a, 4f6e48e, d7d07bd | empty: no hand edits |
| REV-2b | on a copy of the plugin squad: `upgrade --apply --yes`; `squad-spawn process-coach x --dry-run` with the 0.11.8 pin | settings copied byte for byte, overlay unchanged; old pin gets `token-coach` |
| ADR | `git grep 0039` and `0041` at 03517ab | every 0039 left is main's watchdog ADR |
| GOAL-3b | `shared/contracts/skills.md` against the code | line 85 (clash warning) now matches 07's code; 09 changes no skills behaviour |

#### Follow-ups (none breaks an AC)

1. `evidence.md` AC5 says the 47 files hold "the touched tests"; it lists 47 files and misses 11 hits, four of them edited by the diff: `test_architect_handoff`, `test_lazy_hook`, `test_model_effort_settings`, `test_squad_path_guard`. All pass in my run.
2. Tech Lead, deploy notes: `upgrade --apply` also rewrites `plugin.pin`; the rollback line restores only the overlay.
3. Tech Lead: `tasks/plan-tech.md` still says "ADR 0039 last paragraph" for the removal; it is ADR 0041.
4. The deploy check "dry-run on an old pin" shows `process-coach` until that pin's runtime is built (02 follow-up).

#### Re-check on bfa57a7: PASS

`git diff 074220e bfa57a7` changes only the v43 Deploy paragraph and 09's `evidence.md`. `test_processlint`, `test_old_language_inventory`, `test_promotion_0_6_0`, `test_squadupgrade`, `test_instructions`: 105 OK; lint exit 0.
Rollback rehearsed on a scratch squad with main's `squad-process`: old pin written back, then `homes --check` and `--apply --yes` moved the 0.12.0 home to 0.11.8. The old pin is in the upgrade's `process-log.md` row. Outside a squad session `homes` needs `--squad-dir` and `--home` (as the deploy line's own `homes --check` does).
Follow-ups 1, 2 and 4 are fixed in this sha.

## QA blackbox

### QA blackbox, ticket 09, sha 074220e (code 03517ab): PASS

Business AC P2 and M13 (`tasks/ba-ac.md`). No UI, so no screenshots. 5789db5, committed after the hand-in, changes evidence only.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| P2 version | live | read `.claude-plugin/plugin.json` | `"version": "0.12.0"` | pass |
| P2 heading and lines | live | read the top block of `skills/squad-process-update/changelog.md` | `## v43 — 2026-12-11` (AC says v41: Tech Lead ruling, v41 and v42 are taken by main); no v41 block left. It says: role renamed; `token-coach` works through 0.12.x and is removed no earlier than 0.13.0; `upgrade` copies the settings file and rewrites no overlay or skill line, a 0.13.0+ migration does; the wider mandate; deploy and rollback | pass |
| P2 upgrade claim | live | scratch squad with only `token-coach.local.json`: `upgrade --check`, `--apply --yes`, `--apply --yes` again | check lists the copy and writes nothing; apply makes an identical `process-coach.local.json`, keeps the old file, logs one row; second apply lists no copy | pass |
| M13 byte bar | live | scaffolded a plain squad from 939ab55 (01's sha) and from 074220e, `squad-process compose` each role | Manager 48,559 -> 48,518; goal Manager 55,962 -> 55,921; Coach 4,968 (Token Coach) -> 4,926; no "Token Coach" in the new three; `test_dev_rules_size` 9 tests OK | pass |
| Release smoke (merged sha) | live | stub `herdr`, squad pinned 0.12.0: blocked agent with a same-named project skill; normal spawn; `squad-spawn token-coach` | blocked: no prompt, no Enter, `started` false, warning; clash warning says "unknown"; prompt line says "read no other rule file. Read the data files ..."; alias prints "use process-coach; token-coach is removed no earlier than 0.13.0" and records `process-coach` | pass |
| AC1, AC3, AC5, ACF | not mine | | QA whitebox and Tech Lead | n/a |

#### Follow-ups (not FAIL)
- The changelog shows `## v42 — unreleased` under the dated v43 (it came from main).

#### Re-check on bfa57a7: PASS
Diff 074220e..bfa57a7: `changelog.md` (v43 Deploy paragraph) and 09's evidence.md only. Run on a scratch squad pinned to 939ab55 (stub `herdr`).

| Claim | How | What I saw | Result |
|---|---|---|---|
| old-pin dry-run shows `token-coach` only once its runtime is built | live | `squad-spawn process-coach x --dry-run`: no runtime -> `squad:process-coach`; runtime built -> `squad:token-coach` | pass |
| rollback names the old pin | live | `upgrade --apply` logs `Upgraded plugin 0.11.9 939ab55... -> 0.12.0 ...` in `process-log.md` | pass |
| write the old pin back, `homes --check`, `--apply` | live | scope moved to 0.12.0, then after writing the old pin: `--check` lists "moves", `--apply --yes` returns the scope to 0.11.9 939ab55 | pass |

Follow-up (not FAIL): from a plain shell `homes` also needs `--home <scope>`, and `--apply` needs `--yes` (the tool says so).
