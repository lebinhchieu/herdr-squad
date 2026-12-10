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
| AC1 | `SpawnSkillsTest.test_a_stale_override_refuses_the_spawn_...`: exit 2, no herdr log, no labels, no folder: OK | `SpawnSkillsTest` stale test ok in the 829 run: exit 2, no herdr log, labels or folder | stale spawn, two roles: exit 2, 0 herdr calls, worktrees, branches and labels unchanged; right hash delivers |
| AC2 | `RespawnTest.test_a_stale_skill_override_exits_2_...`: exit 2, renamed away then back, no start or close: OK | `RespawnTest` stale test ok; my probe: a prior `dev-1.skills/.../kept` unchanged after the refusal | respawn of a live agent: exit 2, get, rename, rename back, no start or close, skills folder identical |
| AC3 | same spawn test: `upgrade --check` output names `sq-pin` as stale: OK | same spawn test: `upgrade --check` output names `sq-pin` as stale | `upgrade --check` lists `sq-plug` stale with `--resolve`, exit 3 |
| AC4 | same spawn test: `--apply --resolve sq-pin=keep --yes` exit 0, next spawn delivers `sq-pin` with the squad body: OK | same spawn test: `--apply keep --yes` exit 0, next spawn delivers the squad copy | `--apply --resolve sq-plug=keep --yes` exit 0; next spawn delivers the override |
| AC5 | `merge-base --is-ancestor` 98b0eee, 3387e95, 7eca71d, 69ca5e4: 0 each; their files' tests OK | `merge-base --is-ancestor` exit 0 for the 4 heads; tests of their files in the 829 run ok | `is-ancestor` exit 0 for the 4 heads; 36 spawn and respawn tests OK |
| AC6 | `squad-process lint` 0; `lint --squad-dir` on fresh scaffold 0 | `lint` exit 0; `lint --squad-dir` on a fresh scaffold and on this squad: exit 0 | `lint` 0; `lint --squad-dir` on a fresh scaffold 0 |
| AC7 | seven `is-ancestor` exits, all 0 (table above) | `merge-base --is-ancestor` exit 0 for all 14 shas | `is-ancestor` exit 0 for all 7 shas |
| AC8 | `changelog.md` v40 refusal line: bad frontmatter, respawn after `herdr agent get`, renamed back | changelog line read against `bin/squad-respawn:126,152-155` and the seam: accurate | changelog line 14 matches the runs: bad frontmatter and dangling link refuse spawn and respawn, renamed back |
| T1 | tests only, no new mechanism | `git diff 3423c91 c2e28a9` tests and one changelog line: conforms, C1 and C7 hold | not checked: technical, QA whitebox |
| T2 | touched tests and grep hits OK, watchdog via discover 121 OK | `python3 -m unittest` on 27 files: 829 OK; watchdog discover 121 OK | `unittest test_squad_spawn.SpawnSkillsTest test_squad_respawn.RespawnTest` 36 OK; the rest not run by me |
| T3 | windows_safe 14, utf8_helpers 14, instructions 16 OK; no skip | utf8, instructions, windows_safe in the 829 run ok; no test skipped | not checked: technical, QA whitebox |

## QA whitebox

### QA whitebox: ticket 06, sha c2e28a9 (tests 4d30925, changelog c2e28a9; evidence commit cd86dfd) — PASS

Checked in a clone of my own at cd86dfd (evidence-only on top of c2e28a9), SQUAD_* unset. The Tech Lead named c2e28a9 final (DECISION 06).

#### Results
- AC1, AC3, AC4: the new spawn test ran in the 829 below: exit 2 with no herdr log, labels or folder; `upgrade --check` lists `sq-pin` as stale; `--apply --resolve sq-pin=keep --yes` then the same spawn delivers the squad copy.
- AC2: the respawn test: exit 2, renamed away then back, no start or close. Probe (my own edit of the test, not committed): a folder `roles/dev-1.skills/.claude/skills/kept` made before the respawn is unchanged after the refusal, which backs AC8's "folder stays as it was".
- AC5, AC7: `merge-base --is-ancestor` exit 0 for all 14 shas: the 7 in the hand-in and 0fd5288, 054f3b2, 3e8f685, 8c67847, 3423c91, f6158cb, 788eec8 (my passed final shas of 01-05, 07, 08).
- AC6: `squad-process lint` exit 0 on the joined branch; `lint --squad-dir` exit 0 on a fresh `scaffold` and on this squad.
- AC8: the v40 line matches the code: bad frontmatter and unreadable files refuse in the seam, `squad-respawn` renames back after `herdr agent get` (`bin/squad-respawn:126,152-155`).
- T1: tests and one changelog line, no new mechanism; C1, C7 hold.
- T2 + T3: 27 test files (grep hits for squadskills, squad-process skills, squad-spawn, squad-respawn, plus the merged test files, utf8, instructions, windows_safe): 829 OK; watchdog discover 121 OK. No test skipped (the one `skip` hit of my grep is the warning text `user skill ... skipped`).

#### Follow-ups (not blocking)
- The Tech Lead's known gap stands, in `tasks/backlog.md`: `upgrade --check` does not list a bad-frontmatter squad skill with no plugin counterpart.
- 06 has no `checks.md` in `evidence/06/`; the table is only in the ticket's `evidence.md`. I made `evidence/06/checks.md` from it with my column.

## QA blackbox

### QA blackbox: 06 Refuse spawn on a stale skill override

Final sha c2e28a9 (TL `DECISION 06`); branch head cd86dfd adds only `evidence.md` (`git diff --stat c2e28a9 cd86dfd`). Live runs on a scratch clone of cd86dfd with two scratch commits (plugin skill `sq-plug` v1, then changed v2), scratch squad and project, `squad-spawn` / `squad-respawn` under `env -i` with a stub `herdr`/`claude` that logs every call. No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | Pin on v1, override with the right hash: spawn. Then pin v2 (plugin skill changed): spawn `qa-whitebox` and `dev` | right hash: exit 0, override body delivered. Stale: exit 2 both roles, `sq-plug: stale squad copy, squad-base 7d24cbd3 but the plugin skill is 0a721e09; run squad-process upgrade --check`; stub log 0 calls; worktree list, branches, labels unchanged | pass |
| AC2 | live | Live agent `cur1` (started on v1), pin v2, `squad-respawn cur1` | exit 2, same message; herdr calls: `agent get`, `rename cur1 prev-N`, `rename prev-N cur1`; no start, no close; `cur1.skills/` files and mtimes identical; roster row still live | pass |
| AC3 | live | `squad-process upgrade --check` on that squad | `Skills: ... 1 need a decision`, `sq-plug stale: ... (squad-base 7d24cbd3 -> 0a721e09)`, `--resolve sq-plug=<keep \| take>`, exit 3 | pass |
| AC4 | live | `upgrade --apply --resolve sq-plug=keep --yes`, then spawn `qa-whitebox`, and `squad-respawn --dry-run cur1` | apply exit 0, `squad-base = 0a721e09` logged; spawn exit 0, folder holds `SQUAD OVERRIDE BODY`; respawn dry run goes on | pass |
| AC5 | live | `git merge-base --is-ancestor` for the heads of 02, 05, 07, 08 on cd86dfd; `unittest test_squad_spawn.SpawnSkillsTest test_squad_respawn.RespawnTest` | exit 0 each (98b0eee, 3387e95, 7eca71d, 69ca5e4); 36 tests OK | pass |
| AC6 | live | `squad-process lint` on the branch; `squad-process scaffold` into a fresh dir, then `lint --squad-dir` | exit 0; scaffold 0, lint 0 | pass |
| AC7 | live | `is-ancestor` of a572ea0 98b0eee 657a943 2222495 3387e95 7eca71d 69ca5e4 (and f881139) | exit 0 each | pass |
| AC8 | live | Read changelog line 14 of v40, then compared it with the runs above and with a bad-frontmatter folder and a dangling link | Line says: refuses on stale, clash, orphan, bad frontmatter or unreadable files; respawn refuses after `herdr agent get`, renames back, agent and folder as they were. All seen: dangling link `sq-dang` refuses spawn (exit 2, 0 calls) and respawn (get, rename, rename back) | pass |

Also seen: a dangling override link now says `not a skill folder (a file or a dangling link)` and no longer points at `upgrade --check` (07 follow-up 1 is fixed in the merged branch).

#### Verdict
PASS on c2e28a9 (evidence commit cd86dfd is doc-only). AC1 to AC8.

#### Follow-ups (no written AC broken)
1. A refused spawn or respawn still rewrites `roles/<agent>.rules.md` before it refuses (new `st1.rules.md` appeared on a refused spawn; `cur1.rules.md` content and mtime changed on a refused respawn). Not a worktree, label, herdr call or the skills folder, so AC1, AC2 and AC8 hold; the changelog line says "its folder" only.
2. `upgrade --check` says `nothing needs a decision` while spawn refuses on a dangling override link: the TL's backlog gap (bad-frontmatter or broken skill with no plugin counterpart). The refusal message no longer misdirects.
3. 02 AC9 (personal skill wins over delivered) is still unverified.
