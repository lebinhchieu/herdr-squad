## Behaviour

Code sha 4d30925 (merge of 98b0eee, 7eca71d, 69ca5e4 onto 3387e95, no conflicts); AC8 changelog fix in c2e28a9. No code change was needed: the refusal already works through `squad-spawn` and `squad-respawn`; two tests show it.

| Sha | `git merge-base --is-ancestor <sha> HEAD` |
|---|---|
| a572ea0 (01), 98b0eee (02), 657a943 (03), 2222495 (04), 3387e95 (05), 7eca71d (07), 69ca5e4 (08) | exit 0 each |

Tests (run from `tests/`):

| Run | Result |
|---|---|
| `test_squad_spawn` (133, incl. the new stale test), `test_squad_respawn` (35, incl. the new stale test) | OK |
| `test_squadupgrade` 50, `test_squadscaffold` 5, `test_squadskills` 19, `test_squadruntime` 74, `test_squad_start` 49, `test_squadsettings` 25, `test_squad_usage` 37, `test_templates` 8, `test_rules_contract` 18, other grep hits | OK |
| `discover -p test_squad_watchdog.py` | Ran 121, OK |
| `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16 | OK |
| `squad-process lint`; `lint --squad-dir` on a fresh `scaffold` | exit 0; exit 0 |

No test skipped.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `SpawnSkillsTest.test_a_stale_override_refuses_the_spawn_...`: exit 2, no herdr log, no labels, no folder: OK | - | - |
| AC2 | `RespawnTest.test_a_stale_skill_override_exits_2_...`: exit 2, renamed away then back, no start or close: OK | - | - |
| AC3 | same spawn test: `upgrade --check` output names `sq-pin` as stale: OK | - | - |
| AC4 | same spawn test: `--apply --resolve sq-pin=keep --yes` exit 0, next spawn delivers `sq-pin` with the squad body: OK | - | - |
| AC5 | `merge-base --is-ancestor` 98b0eee, 3387e95, 7eca71d, 69ca5e4: 0 each; their files' tests OK | - | - |
| AC6 | `squad-process lint` 0; `lint --squad-dir` on fresh scaffold 0 | - | - |
| AC7 | seven `is-ancestor` exits, all 0 (table above) | - | - |
| AC8 | `changelog.md` v40 refusal line: bad frontmatter, respawn after `herdr agent get`, renamed back | - | - |
| T1 | tests only, no new mechanism | - | - |
| T2 | touched tests and grep hits OK, watchdog via discover 121 OK | - | - |
| T3 | windows_safe 14, utf8_helpers 14, instructions 16 OK; no skip | - | - |
