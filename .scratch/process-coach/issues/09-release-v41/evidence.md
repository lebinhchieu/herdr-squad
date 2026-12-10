# Evidence 09: release v43 (ticket title: v41), version 0.12.0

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

- AC4 / M13: composed bytes, fixture and command of ticket 04, `--plugin-root` the worktree. After the `main` merge the two Manager sizes were 85 B over; the shorter resume sentence fixed it.

| Role | Home | Base (01) | After main merge | Now |
|---|---|---|---|---|
| manager | scopes/s | 48,527 | 48,612 | 48,486 |
| manager | goals/g | 55,962 | 56,047 | 55,921 |
| process-coach | scopes/s | 4,936 | 4,894 | 4,894 |

- AC5 and SQ-10: `cd tests && python3 -m unittest <47 files>` on 03517ab: 1119 tests OK, none skipped; `claude plugin test` inside it 657 pass, 0 fail. The 47 files hold `test_windows_safe`, `test_utf8_helpers`, `test_instructions`, `test_dev_rules_size`, the touched tests and the `grep` hits of the merged paths:
  test_coach_alias test_crlf_squad_files test_dev_rules_size test_hooks_json test_instructions test_old_language_inventory test_po_inbox_mod test_promotion_0_6_0 test_qab_optional test_rules_contract test_rules_wording test_session_lookup test_sizes test_small_files_equivalence test_squadboard_active test_squadboard_git test_squadboard_list test_squadboard_server test_squadboard_tasks test_squadcommands test_squadcompose test_squad_log_message test_squad_manager_guard test_squadpick test_squadplan test_squad_respawn test_squadrules test_squadruntime test_squadscaffold test_squadsettings test_squadskills test_squad_spawn test_squad_start test_squadtask test_squadtickets test_squadtree test_squadupgrade test_squad_usage test_squad_watchdog test_team_cli test_team_duties test_team_lead_perms test_team_models test_templates test_utf8_helpers test_windows_safe test_winlaunch
- ACF: not run by the Developer. The Tech Lead runs `--tz` once on the final sha and adds the receipt here.
- Also done: ticket 05's evidence now holds both QA reviews and its AC3 line quotes their live probes.

## Checks
| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `git merge-base --is-ancestor`: 8 shas exit 0 | | |
| AC2 | v43 block read against each `## Changelog lines` | | |
| AC3 | `squad-process lint` 0; `upgrade --check` on 3 squads, 0 need a decision | | |
| AC4 | compose: 48,486 / 55,921 / 4,894 | | |
| AC5 | 47 files, 1119 tests OK, none skipped | | |
| P2 | `plugin.json` 0.12.0; heading `## v43 — 2026-12-11` | | |
| M13 | same compose run as AC4 | | |
| ACF | - (Tech Lead's run) | | |
