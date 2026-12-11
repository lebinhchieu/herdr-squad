# Evidence 02: rename Token Coach to Process Coach
## Behaviour
- Moves: `git mv agents/token-coach.md agents/process-coach.md` (title "Process Coach", `name: process-coach`), `git mv templates/squad/settings/token-coach.json process-coach.json`. ADR draft committed as `docs/adr/0039-process-coach.md`; drafts of tickets 02-10 as `.scratch/process-coach/issues/NN-<slug>.md`.
- `bin/squadrules.py`: `ROLE_ALIASES`, one `canon()`; `ROLES`, `IMPLICIT_ROLES` hold `process-coach`; `_roles()` returns canonical names without repeats. `squadrules_cli` (compose, skills, phase, team) and `squadskills` (`squad-roles` check, reach, `targets`) canon. Raw attribute lines are not rewritten.
- `bin/squad-spawn`: both names accepted; the role is `process-coach` until the runtime is known, then `token-coach` when `$runtime/agents/process-coach.md` is missing (dry run without a materialised pin: the running plugin). Notice only for `token-coach` typed on a new root. `scope.md` `model token-coach:` and `model process-coach:` both set the Coach's model. Settings: own `<role>.local.json`, else the other name's. Coach-phase print for both names.
- `squadsettings.py` falls back to the other name; `squadreport_rollup.py` groups `token-coach` / `Token Coach` / `process-coach` as `process-coach`; `squad-respawn`, `squad-retire`, `squad-spawn` guards refuse a Team Lead on both names; `squadlabel` shows "Process Coach" for both.
- Texts: iterations, files, safety, closing, spawning, sizes, starting, manager and team-lead cards, CONTEXT.md. CONTEXT.md's `_Avoid_: Token Coach` is left to ticket 10 (P1), so that AC1's grep stays within its list.
- AC9, composed bytes (command of ticket 04, fixture `team: tech-lead, qa-white, qa-black`), before at 01 head 939ab55 (plan-tech) and after on this change:

| Role | Home | Before | After |
|---|---|---|---|
| manager | scopes/s | 48,527 | 48,485 |
| manager | goals/g | 55,962 | 55,920 |
| process-coach | scopes/s | 4,936 | 4,914 |

  `test_dev_rules_size`: OK, no limit changed.
- AC2 and AC3: `SpawnCoachNameTest` in `tests/test_squad_spawn.py` (old pin = `git archive c8ea7a8`): new pin `--dry-run`, both names give `--agent squad:process-coach`, the notice only for `token-coach`; old pin, both names: exit 0, `--agent squad:token-coach`, `--plugin-dir` at the pin, rules file holds ITER-7, effective settings hold the squad's `token-coach.local.json` entry, JSON and roster record `token-coach`.
- AC4, AC5, AC11, R8: `tests/test_coach_alias.py`: `compose` for every role of `ROLES` against the 0.11.8 archive exits 0; an overlay `add` op and a skill with `token-coach` reach `process-coach`, lint exit 0 and silent; with `process-coach` named in an overlay or a squad skill lint exits 0 with 2 warnings, the plugin's own rules give none; rollup groups the Coach as one role.
- AC6: `tests/test_team_lead_perms.py` now loops `manager`, `process-coach`, `token-coach`, `team-lead` for spawn, plus roster rows `process-coach` and `token-coach` for respawn and retire (exit 2).
- AC7, AC8: `SpawnCoachNameTest` (`token-coach.local.json` only: allow entry present; own name wins when both exist; `model token-coach: sonnet low` gives `--model sonnet --effort low`).

## AC1 listing
`git grep -n -i -E 'token.?coach' -- agents bin templates CONTEXT.md`:

```
agents/process-coach.md:17:In a proposal's overlay `roles:` or `aware:` line and a skill's squad-roles line write `token-coach` through 0.12.x: older 
bin/squad-respawn:60:    manager|process-coach|token-coach) echo "a Team Lead may not respawn $name ($role)" >&2; exit 2 ;;
bin/squad-retire:17:    ""|manager|process-coach|token-coach|team-lead) echo "a Team Lead may not retire ${name} (${row_role:-no roster row}); it reti
bin/squad-spawn:10:       (token-coach: the old name of process-coach, kept through 0.12.x)
bin/squad-spawn:94:case $role in manager|ba|team-lead|tech-lead|qa-whitebox|qa-blackbox|dev|process-coach|token-coach|designer|architect) ;;
bin/squad-spawn:96:# token-coach is the old name of process-coach (ADR 0039): both work through 0.12.x. The role is process-coach from here on;
bin/squad-spawn:97:# once the runtime is known it becomes the name that runtime's agents/ folder has (older pins: token-coach).
bin/squad-spawn:99:[[ $role != token-coach ]] || role=process-coach
bin/squad-spawn:105:    manager|process-coach|token-coach) echo "a Team Lead may not spawn $typed_role" >&2; exit 2 ;;
bin/squad-spawn:239:    [[ $line =~ ^model[[:space:]]*: || $line =~ ^model[[:space:]]+[a-z][a-z-]*[[:space:]]*: || $line =~ ^model[[:space:]]+(manager
bin/squad-spawn:242:      [[ $r != token-coach ]] || r=process-coach  # both names set the Coach's model
bin/squad-spawn:293:  if [[ $role == process-coach && ! -f $role_root/agents/process-coach.md ]]; then role=token-coach; fi
bin/squad-spawn:294:  [[ $typed_role != token-coach || $role != process-coach ]] || echo "notice: use process-coach; token-coach is removed no earlier
bin/squad-spawn:347:    process-coach) [[ ! -f $squad_dir/settings/token-coach.local.json ]] || lrole=token-coach ;;
bin/squad-spawn:348:    token-coach) [[ ! -f $squad_dir/settings/process-coach.local.json ]] || lrole=process-coach ;;
bin/squad-spawn:740:if [[ $role == process-coach || $role == token-coach ]]; then
bin/squadlabel.py:16:    "designer": "Designer", "architect": "Architect", "process-coach": "Process Coach", "token-coach": "Process Coach",
bin/squadreport_rollup.py:70:    """One role for the Coach across the rename (ADR 0039): `token-coach` and `Token Coach` group as `process-coach`."""
bin/squadreport_rollup.py:72:    return "process-coach" if s.strip().lower().replace(" ", "-") in ("token-coach", "process-coach") else s
bin/squadrules.py:25:# An old role name still read through 0.12.x (ADR 0039): older pins and the squad's overlay and skills say `token-coach`.
bin/squadrules.py:27:ROLE_ALIASES = {"token-coach": "process-coach"}
bin/squadrules.py:304:    """The current name of a role: `token-coach` reads as `process-coach`, every other name as itself."""
bin/squadrules.py:315:    return [f"{OVERLAY_FILE}:{o.line}: {o.id} names process-coach in {k}:; write token-coach through 0.12.x "
bin/squadrules_cli.py:66:    a.role = sr.canon(a.role)  # `token-coach` is the old name of `process-coach` (ADR 0039)
bin/squadsettings.py:21:ROLE_ALIASES = {"token-coach": "process-coach"}  # same table as squadrules.ROLE_ALIASES (this module imports no rules)
bin/squadskills.py:331:            out.append(f"{SQUAD_SKILLS}/{name}: squad-roles names process-coach; write token-coach through 0.12.x "
```
Alias table (`squadrules.py`, `squadsettings.py`, `squadreport_rollup.py`), guards (`squad-respawn`, `squad-retire`, `squad-spawn`), label entry, the notice, the settings fallback (`squad-spawn`), the model-line names, the older-pin role lines and the one card line (`agents/process-coach.md:17`).

## Tests
Run as `cd tests && python3 -m unittest <file>`, all OK: touched files, every `grep -rl` hit, SQ-10 (`test_windows_safe`, `test_utf8_helpers`, `test_instructions`), `test_dev_rules_size`, `test_qab_optional`, `test_session_lookup`, `test_squadsettings`, `test_squadskills`, `test_squadscaffold`, `test_squadruntime`, `test_squad_respawn`, `test_squad_label`, `test_squadlabel`, `test_squadinbox`, rollup tests. `bin/squad-process lint`: exit 0, no output.

## Changelog lines
- Role renamed: Token Coach is now Process Coach (`squad-spawn process-coach`); `token-coach` still works through 0.12.x and is removed no earlier than 0.13.0 (a notice is printed).
- A spawn names the Coach as its plugin root knows it: older pins keep `token-coach` (card, rules, settings, roster).
- Overlay and skill lines keep `token-coach` through 0.12.x; `squad-process lint` warns when one names `process-coach`. `settings/process-coach.local.json` wins over `token-coach.local.json`.

## Checks

<!-- ticket 02 checks: Dev column filled; QA columns are theirs -->
| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `git grep -n -i -E 'token.?coach' -- agents bin templates CONTEXT.md`: 26 lines, all in the allowed set (evidence.md `## AC1 listing`) | `git grep -n -i -E 'token.?coach' 1c283cd -- agents bin templates CONTEXT.md`: 26 lines, read each; whole-repo grep outside tests, .scratch, docs/adr and the changelog: no hit |   not mine (grep, code folders): QA whitebox |
| AC2 | `test_squad_spawn.SpawnCoachNameTest.test_a_new_pin_...`: OK | `python3 -m unittest test_squad_spawn` (137 OK, includes SpawnCoachNameTest); `git show 1c283cd:bin/squad-spawn` lines 94-99 and 287-295 read |   `squad-spawn` both names, new pin: same agent, notice only for `token-coach`: pass |
| AC3 | `SpawnCoachNameTest.test_an_old_pin_gets_...` (git archive c8ea7a8): OK | same run, old root from `git archive c8ea7a8`; code read of the role_root rule |   old-pin squad, both names: exit 0, token-coach agent, 0.11.8 runtime, ITER-7, settings marker, roster `token-coach`: pass |
| AC4 | `test_coach_alias ...every_role_against_the_0_11_8_runtime`: OK | `python3 -m unittest test_coach_alias` (5 OK, none skipped) |   `compose` 11 role names vs 0.11.8 runtime: all exit 0 |
| AC5 | `test_coach_alias ...reach_process_coach_and_lint_is_silent`: OK | same file; by hand: overlay ops with `roles: manager, token-coach`, `aware: token-coach, dev`, `roles: token-coach, process-coach` and a skill with `squad-roles: dev, token-coach`: `squad-process compose` and `skills` reach process-coach and token-coach alike, `lint` exit 0 |   overlay and skill with `token-coach` reach the Coach, lint exit 0 silent: pass |
| AC6 | `test_team_lead_perms` (both names, both roster rows): 14 OK | `python3 -m unittest test_team_lead_perms` (14 OK); diff of the test read: both names, both roster rows |   TL spawn, respawn, retire, both names and rows: exit 2; Manager: exit 0: pass |
| AC7 | `SpawnCoachNameTest.test_either_settings_file_...`: OK | `SpawnCoachNameTest` in test_squad_spawn; `bin/squadsettings.py` effective fallback read |   token-coach.local.json only: allow marker in process-coach spawn settings: pass |
| AC8 | `SpawnCoachNameTest.test_scope_md_model_line_...`: OK | `SpawnCoachNameTest` in test_squad_spawn; `bin/squad-spawn` model-line code read |   `model token-coach: haiku low` gives `--model haiku --effort low`: pass |
| AC9 | `test_dev_rules_size` OK; bytes 48,527 to 48,485, 55,962 to 55,920, 4,936 to 4,914 | `squad-process compose` on a fixture (team tech-lead, qa-white, qa-black), base 61a6ff7 archive vs 1c283cd: manager 48,527 to 48,485, goal manager 55,962 to 55,920, coach 4,936 to 4,914, dev 5,912 both; `python3 -m unittest test_dev_rules_size` OK, file not in the diff |   compose bytes base vs new: manager 48,566 to 48,524, Coach 4,979 to 4,959: pass (goal Manager: QA whitebox) |
| AC10 | touched and grep-hit test files, test_windows_safe, test_utf8_helpers, test_instructions: OK; `squad-process lint` exit 0; `## Changelog lines` present | `python3 -m unittest` on 43 files (touched files, grep hits, SQ-10 three, rollup, label, runtime, respawn, retire, watchdog): all OK; `bin/squad-process lint` exit 0; `## Changelog lines` read |   not mine (tests): QA whitebox |
| AC11 | `test_coach_alias ...lint_warns_but_exits_0...`: OK | `test_coach_alias` lint test OK; by hand lint of the fixture above: exit 0, one warning for the overlay op naming process-coach |   overlay and skill naming `process-coach`: warning, lint exit 0; plugin lint silent: pass |
| R7 | same as AC3 | same as AC3 |   same as AC3: pass |

## QA whitebox

### QA whitebox: ticket 02 (rename Token Coach to Process Coach)

Sha `1c283cd` (base `61a6ff7`, 01's passed sha). Run in a detached worktree. **Verdict: PASS** (sent to `plugin-dev-process-coach-2 [6c3596]`).

#### Checks
| AC | Result |
|---|---|
| AC1 | 26 lines, as in the evidence; every line is the alias table, a guard, the label entry, the notice, the settings fallback, the model-line names, the older-pin role lines, the lint warnings of AC11, the usage text or the one card line. No hit anywhere else in the repo outside tests, `.scratch`, `docs/adr` and the changelog |
| AC2, AC3, AC7, AC8 | `test_squad_spawn` 137 OK (`SpawnCoachNameTest`, old pin from `git archive c8ea7a8`); code read at `bin/squad-spawn` 94-99, 287-295, 340-357 |
| AC4, AC5, AC11 | `test_coach_alias` 5 OK, none skipped. By hand: overlay ops with `roles: manager, token-coach`, `aware: token-coach, dev`, `roles: token-coach, process-coach` and a skill with `squad-roles: dev, token-coach`: `compose` and `skills` give the same result for `process-coach` and `token-coach`; no duplicated rule; `lint` exit 0 with one warning for the op that names `process-coach` |
| AC6 | `test_team_lead_perms` 14 OK: spawn under both names; respawn and retire on a `process-coach` and a `token-coach` roster row, exit 2 under `team-lead`, work without it |
| AC9 | `compose` on the ticket-04 fixture, base archive against `1c283cd`: manager 48,527 to 48,485, goal manager 55,962 to 55,920, coach 4,936 to 4,914 (same as the evidence); dev 5,912 both. `test_dev_rules_size` OK and not in the diff |
| AC10 | 43 test files run with `python3 -m unittest`, all OK, none skipped: touched files, `grep -rl` hits, SQ-10 three, rollup, label, runtime, respawn, retire, watchdog, upgrade. `bin/squad-process lint` exit 0. `## Changelog lines` present |
| R1-R5, R7-R9 | Code and tests read: label "Process Coach" for both names; rollup groups `token-coach`, `Token Coach`, `process-coach`; old-pin rules file holds ITER-7; roster and JSON record `token-coach` on an old pin |
| Drafts, ADR | `docs/adr/0039-process-coach.md` is the ADR draft byte for byte; drafts 02-10 committed (07-09 differ from today's `tasks/` only by the later Tech Lead edits) |

#### Follow-ups (not blocking)
1. AC1's list names six kinds of line; the code also needs the usage text, the model-line regex (AC8) and the lint warning text (AC11) to say `token-coach`. The evidence explains each. Suggest the BA or Tech Lead widen AC1's wording when the ticket is promoted.
2. The `token-coach` notice is printed only in composed mode (`bin/squad-spawn:294`). A legacy squad (no `process.local.md`) that types `token-coach` gets `process-coach` silently. No AC names legacy mode (SQ-29).
3. `--dry-run` on an old pin that is not yet materialised previews `--agent squad:process-coach` (`bin/squad-spawn:291` falls back to the running plugin), while the real spawn uses `token-coach`. AC2 covers a new pin only.
4. A squad's old full settings file `settings/token-coach.json` (not `.local.json`) is no longer found once the role is `process-coach` (`bin/squad-spawn:355`), and there is no warning. AC7 names only `.local.json`. Code read only, not run.
5. `evidence.md` says the card line is at `agents/process-coach.md:21`; it is line 17.

## QA blackbox

### QA blackbox, ticket 02, sha 1c283cd: PASS

Setup: own detached checkout of 1c283cd, a scratch project with squads `s` (pin 0.11.9 1c283cd) and `o` (pin 0.11.8 c8ea7a8), scaffolded by `squad-process scaffold`; stub `herdr` and `claude` on PATH, so `"started": false` and the "did not start" warning are the stub's, not a finding. `SQUAD_PLUGIN_DIR` = the checkout. No UI, so no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| R1 | live | `squad-spawn process-coach s-coach-sc --scope sc --prompt hi`; `--dry-run` for the label | exit 0; JSON `"role":"process-coach"`; label "🤖 Process Coach"; `--agent squad:process-coach`; delivered card `agents/process-coach.md`, "You are the **Process Coach**"; `roles/<name>.rules.md` holds ITER-7, 8, 9, 13, 14, 18; roster row `process-coach` | pass |
| R2 / AC2 | live | same with `token-coach` | exit 0; JSON role `process-coach`; one stderr line "notice: use process-coach; token-coach is removed no earlier than 0.13.0"; same agent; no notice for `process-coach` | pass |
| R3 / AC6 | live | `SQUAD_ROLE=team-lead`: spawn both names; respawn and retire on a `process-coach` row and a `token-coach` row | spawn x2, respawn x2, retire x2: exit 2 with a refusal. Without `SQUAD_ROLE`: respawn and retire exit 0 on both rows | pass |
| R4 | live | `squad-process rule` ITER-6, 6b, 6c, 7, 8, 9, 10, 13, 14, 15, 18; `compose` manager, team-lead, process-coach; `phase coach`; delivered card | 0 matches of "Token Coach"/`token-coach` in all of them; ITER-6 says `squad-spawn process-coach`; the Coach compose holds ITER-7 to ITER-9; the card has one `token-coach` line, the allowed overlay/skill-roles line; the coach phase prints after a spawn under both names | pass |
| R5 | live | ITER-6 and ITER-13 text | `<squad>-coach-<scope>`, `iterations/<n>.coach.md`, `coach/<goal>.coach.md`, `*.coach.md` unchanged | pass |
| R7 / AC3 | live | squad `o` (pin c8ea7a8, own `settings/token-coach.local.json` with a marker), spawn both names | both exit 0; `--agent squad:token-coach`; `--plugin-dir` the 0.11.8 runtime; rules file holds ITER-7; marker present in the effective settings; JSON and roster record `token-coach`. The line "pin is plugin 0.11.8 but the running plugin is 0.11.9" also prints on base 61a6ff7 | pass |
| R8 | live | `squad-report rollup` over two copies of real closed-scope reports, one role renamed `token-coach`, one `process-coach` | one role `process-coach` with the summed cost; no `token-coach` | pass |
| R9 | live | `squad-respawn --force` and `squad-retire` as Manager on both rows | respawn exit 0, `--agent squad:process-coach`, coach phase printed; retire exit 0 `retired`, both rows | pass |
| AC4 | live | `squad-process compose <role>` for all 9 roles plus both Coach names, `--plugin-root` the 0.11.8 runtime | all exit 0 | pass |
| AC5 / AC11 | live | overlay `add` and squad skill naming `token-coach`; then naming `process-coach` | `token-coach`: reaches the Coach (compose and skills seam), lint exit 0, no warning. `process-coach`: lint exit 0 with the warning "write token-coach through 0.12.x"; the plugin's own `squad-process lint` exit 0, silent | pass |
| AC7 | live | only `settings/token-coach.local.json`; spawn `process-coach` | its allow entry is in `roles/<name>.settings.json` | pass |
| AC8 | live | scope.md `model token-coach: haiku low`; spawn `process-coach` | `--model haiku --effort low` | pass |
| AC9 | live | `compose` on base 61a6ff7 and 1c283cd, same scratch squad (team: tech-lead, qa-white, qa-black) | manager 48,566 to 48,524; Coach (as `token-coach` on base) 4,979 to 4,959: not above. Goal Manager and `test_dev_rules_size`: QA whitebox | pass |
| AC1, AC10 | not mine | grep over code folders, test runs | QA whitebox | n/a |

#### Follow-ups (no AC broken)
- The delivered card's description and stance still carry the token-saving job; ticket for M1 changes it.
- A respawn of a `token-coach` roster row on a new pin keeps the row's role `token-coach` (the session runs `process-coach`); both rows work for respawn and retire, so no AC fails.
