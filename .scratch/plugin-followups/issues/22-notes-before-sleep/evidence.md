# Evidence: 22 Save notes before the computer sleeps

## Behaviour

Code sha `afc80e32` (base `19f9660a`). A sleep that falls due now asks every large, idle squad agent on the machine to save its notes, respawns each one lazy once saved, then suspends, 600 s after the first prompt at the latest. How to check: `python3 -m unittest discover -s tests -p test_squad_watchdog.py` (class `SleepNotesTest`).

**B1.** Two temp squads, a `PATH` stub for `herdr`, `squad-respawn` replaced by a stub in a copy of `bin/`, a temp `CLAUDE_CONFIG_DIR`, `SQUAD_*`, `SCOPE_DIR`, `GOAL_DIR` and `HERDR_*` unset, `SQUAD_WATCHDOG_SLEEP_CMD` writing a marker file. `squad-watchdog tick --now` on squad a at 08:00, 08:05, 08:07, 08:08, 08:11, 08:14, 08:15 UTC; `dev-a` writes its notes at 08:06, `dev-b` never. `watchdog.log` (`$T` = the temp folder):

```
2027-01-15T08:05:00Z sleep due: nobody on this machine has worked for 5 min; large agents save their notes first
2027-01-15T08:05:00Z sleep: prompted dev-a
2027-01-15T08:05:00Z sleep: prompted dev-b
2027-01-15T08:05:00Z hold: started (sleep.hold); no messages or respawns
2027-01-15T08:07:00Z sleep: respawned lazy dev-a
2027-01-15T08:15:00Z sleep: not saved: dev-b
2027-01-15T08:15:00Z hold: ended
2027-01-15T08:15:00Z sleep pc: team idle; nobody on this machine has worked for 15 min (the PO asked for sleep-when-idle); the switch goes off, then the computer suspends
```

Calls to the `herdr` stub:

```
herdr agent prompt dev-a SLEEP: dev-a, the computer sleeps soon. Write $T/repo-a/.claude/squads/t/scopes/s1/roles/dev-a.notes.md now (NOTE-1), one turn, nothing else; you are restarted afterwards.
herdr agent prompt dev-b SLEEP: dev-b, the computer sleeps soon. Write $T/repo-b/.claude/squads/t/scopes/s1/roles/dev-b.notes.md now (NOTE-1), one turn, nothing else; you are restarted afterwards.
```

Respawn stub: `squad-respawn dev-a --lazy SCOPE_DIR=repo-a/.claude/squads/t/scopes/s1 HERDR_WORKSPACE_ID=ws-a`. Suspend stub: `suspend stub; sleep.hold files left: 0`. Both switches `off`.

**Tests**, `PYTHONDONTWRITEBYTECODE=1`, `discover -s tests`, one file at a time, stdin closed, all on `afc80e32`. Every `test_*.py` hit of `grep -rl "squad-watchdog\|squadboard_agents" tests/`, and the SQ-10 files.

| File | Result |
|---|---|
| `test_squad_watchdog.py` | 144 OK |
| `test_squadboard_agents.py` | 10 OK |
| `test_squadboard_inbox.py` | 13 OK |
| `test_squad_spawn.py` | 142 OK |
| `test_squad_start.py` | 60 OK |
| `test_squad_log_message.py` | 24 OK |
| `test_squadtickets.py` | 23 OK |
| `test_squadtask.py` | 22 OK |
| `test_squadcommands.py` | 9 OK |
| `test_windows_safe.py` (SQ-10) | 14 OK |
| `test_utf8_helpers.py` (SQ-10) | 14 OK |
| `test_instructions.py` (SQ-10) | 16 OK |

"Fails on base": `test_squad_watchdog.py` of `afc80e32` in a `git archive` copy of `19f9660a` gives 8 failures, all 8 tests of `SleepNotesTest`.

`test_squadboard_inbox.py` hung once for 10 min when run with the tool shell's open stdin: it starts `squad-inbox answer`, which reads stdin. With `</dev/null` it passes in 4 s. That code is not touched by this ticket.

**Live, read only** (REV-5a), no send: `agents_mod.fetch({"ids": True})`, `squad_agents` and `sleep_skip` on the running `herdr`: 5 agents, all with a session and a workspace, all 5 found in `scopes/team-switch`; 2 `working`, 3 idle and large (they would be asked).

No real suspend, account switch, cswitch, respawn of a live agent or herdr prompt in any check. The full suite was not run.

## Review

Fresh-context review (sonnet, high, no fork) of the diff before the commit. All 5 findings fixed:

| Finding | Fix |
|---|---|
| A respawned agent that works did not abort | only an agent whose notes are pending may work |
| Two owners could start a phase at once | owner checked again before the holds |
| Deadline pass suspended after respawns | after a respawn, one more pass |
| A computer sleep inside a phase: suspend at once | a gap over 5 min (or 3 intervals) drops it |
| Respawn by name could hit another pane | found only when herdr name = roster name |

AC5's wake part had no test; the AC5 test now has a blocked roster agent. The found rule is stricter than the ticket's wording: the herdr name must match the roster row as well as the session.

`bin/squadboard_agents.py` (Tech Lead's yes): `session` and `workspace_id` only with `sel["ids"]`, so the board's rows are unchanged.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `SleepNotesTest.test_large_agents_of_two_squads_...`: OK; B1 | - | - |
| AC2 | same test: OK; B1 (one respawn, switches off) | - | - |
| AC3 | `test_an_agent_that_never_writes_holds_the_sleep_for_600_s_...`: OK | - | - |
| AC4 | `test_blocked_out_of_quota_small_switch_held_and_other_sessions_...`: OK | - | - |
| AC5 | `test_the_phase_sends_no_nudge_wake_or_cold_prompt` and AC1's test: OK; B1 marker | - | - |
| AC6 | `test_an_agent_not_asked_that_works_or_the_switch_going_off_...`: OK | - | - |
| AC7 | `test_two_homes_with_the_switch_on_run_one_phase_and_one_sleep`: OK | - | - |
| AC8 | `git merge-base --is-ancestor 974e80f3 HEAD`: exit 0 | - | - |
