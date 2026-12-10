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
Alias table (`squadrules.py`, `squadsettings.py`, `squadreport_rollup.py`), guards (`squad-respawn`, `squad-retire`, `squad-spawn`), label entry, the notice, the settings fallback (`squad-spawn`), the model-line names, the older-pin role lines and the one card line (`agents/process-coach.md:21`).

## Tests
Run as `cd tests && python3 -m unittest <file>`, all OK: touched files, every `grep -rl` hit, SQ-10 (`test_windows_safe`, `test_utf8_helpers`, `test_instructions`), `test_dev_rules_size`, `test_qab_optional`, `test_session_lookup`, `test_squadsettings`, `test_squadskills`, `test_squadscaffold`, `test_squadruntime`, `test_squad_respawn`, `test_squad_label`, `test_squadlabel`, `test_squadinbox`, rollup tests. `bin/squad-process lint`: exit 0, no output.

## Changelog lines
- Role renamed: Token Coach is now Process Coach (`squad-spawn process-coach`); `token-coach` still works through 0.12.x and is removed no earlier than 0.13.0 (a notice is printed).
- A spawn names the Coach as its plugin root knows it: older pins keep `token-coach` (card, rules, settings, roster).
- Overlay and skill lines keep `token-coach` through 0.12.x; `squad-process lint` warns when one names `process-coach`. `settings/process-coach.local.json` wins over `token-coach.local.json`.

