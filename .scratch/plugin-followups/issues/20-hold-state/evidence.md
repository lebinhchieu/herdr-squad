# Evidence: 20 A held agent is left alone

## Behaviour

Code sha `bfe342b8` (base `dc8db2c8`). While `<home>/switch.hold` or `<home>/sleep.hold` is active, the watchdog sends nothing and respawns nothing, and `squad-spawn` refuses. A hold written while the cold-cache pass runs stops the rest of that pass. How to check: `python3 -m unittest discover -s tests -p test_squad_watchdog.py` and `-p test_squad_spawn.py`.

**B1 and B2** on a temp squad, a `PATH` stub for `herdr`, a temp `CLAUDE_CONFIG_DIR`, `SCOPE_DIR`, `GOAL_DIR` and `SQUAD_NAME` unset. `switch.hold` is `{"until": <2027-01-16>, "names": ["t-dev-s1"]}`.

B1, `squad-watchdog tick` at 08:00 and 08:20 UTC of 2027-01-15, with a `ready` ticket and all agents idle. `watchdog.log`:

```
2027-01-15T08:00:00Z hold: started (switch.hold); no messages or respawns
2027-01-15T08:00:00Z idle start: nobody works and work waits (03 ready). Agents: t-mgr-s1 idle, t-tl-s1 idle, t-dev-s1 idle
```

Sent list (calls to the `herdr` stub): empty, 0.

B2, `squad-spawn dev t-dev-s1 --scope s1 --dry-run` on that home:

```
account switch or sleep hold (<home>/switch.hold): spawn t-dev-s1 after it ends
exit 2
```

`roster.md` unchanged, 0 `herdr` calls.

After the hold file is removed, the tick at 08:21 logs `hold: ended` and sends the 5 and 15 minute nudges (2 `herdr` calls).

**Tests**, `PYTHONDONTWRITEBYTECODE=1`, `discover -s tests`, one file at a time. First every `test_*.py` hit of `grep -rlE 'squad-watchdog|squad-spawn|squadhold' tests/` on `00941934`; after the review fix `bfe342b8`, the hits of `squad-watchdog|squadhold|SpawnHold` and the SQ-10 files again. B1 and B2 are from `bfe342b8`.

| File | Result | On |
|---|---|---|
| `test_squad_watchdog.py` | 136 OK | `bfe342b8` |
| `test_squad_spawn.py` | 142 OK | `bfe342b8` |
| `test_squad_start.py` | 60 OK | `bfe342b8` |
| `test_squad_log_message.py` | 24 OK | `bfe342b8` |
| `test_squadtickets.py` | 23 OK | `bfe342b8` |
| `test_squadtask.py` | 22 OK | `bfe342b8` |
| `test_squadcommands.py` | 9 OK | `bfe342b8` |
| `test_windows_safe.py` (SQ-10) | 14 OK | `bfe342b8` |
| `test_utf8_helpers.py` (SQ-10) | 14 OK | `bfe342b8` |
| `test_instructions.py` (SQ-10) | 16 OK | `bfe342b8` |
| `test_squad_respawn.py` | 35 OK | `00941934` |
| `test_squadruntime.py` | 74 OK | `00941934` |
| `test_squad_usage.py` | 37 OK | `00941934` |
| `test_squadsettings.py` | 25 OK | `00941934` |
| `test_squad_manager_guard.py` | 25 OK | `00941934` |
| `test_team_models.py` | 19 OK | `00941934` |
| `test_rules_contract.py` | 18 OK | `00941934` |
| `test_session_lookup.py` | 16 OK | `00941934` |
| `test_team_lead_perms.py` | 14 OK | `00941934` |
| `test_winlaunch.py` | 9 OK | `00941934` |
| `test_templates.py` | 8 OK | `00941934` |
| `test_crlf_squad_files.py` | 6 OK | `00941934` |
| `test_old_language_inventory.py` | 2 OK | `00941934` |

"Fails on base": the new tests against `bin/squad-watchdog` and `bin/squad-spawn` of `dc8db2c8`, in a `git archive` copy, gave 6 failures in the watchdog file (AC1, AC2, AC3, goal home) and 3 in `SpawnHoldTest` (AC5-AC7). AC4 is a guard that passes on both. The mid-pass test added after the review fails with the `bin/` of `00941934`.

No real suspend, account switch, cswitch, respawn of a live agent or herdr prompt in any check.

## Review

Fresh-context review (sonnet, high) of `dc8db2c8..00941934`: no blocking bug, AC1-AC7 hold. Table in `## Checks`.

| # | Finding | Outcome |
|---|---|---|
| 1 | Medium-low: holds read once per pass, so one written during a suspend or a blocking respawn did not stop later prompts or respawns | fixed in `bfe342b8`: read again per agent in the cold pass and before fallback and unsent; test `test_a_hold_written_during_a_respawn_stops_the_rest_of_the_pass` |
| 2 | Low: a very deeply nested hold file raised `RecursionError` | fixed in `bfe342b8`: counts as not JSON, so not active |
| 3 | Low: right after a long hold the goal watchdog may send a scope fallback nudge before the scope sends its own nudges | not changed: needs a hold over an idle spell of 20 minutes or more; both messages are true then |
| 4 | Low: after a hold longer than 15 minutes of an idle spell, the 5 and 15 minute nudges go out in one pass | not changed: the ticket says what is still due goes out after the hold; the same happens today after any gap between passes |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `ColdCacheTest.test_a_held_home_gets_no_cold_prompt_respawn_or_notice`: pass | - | - |
| AC2 | `ColdCacheTest.test_notes_saved_during_a_hold_do_not_answer_an_older_prompt`: pass | - | - |
| AC3 | `test_a_hold_keeps_back_nudges_and_wakes_and_they_go_out_after_it`: pass; B1 | - | - |
| AC4 | `ColdCacheTest.test_a_hold_that_is_missing_past_or_not_json_changes_nothing`: pass | - | - |
| AC5 | `SpawnHoldTest.test_a_held_home_refuses_before_any_herdr_call_or_write`: pass; B2 | - | - |
| AC6 | `SpawnHoldTest.test_a_respawn_passes_unless_a_hold_lists_the_name`: pass | - | - |
| AC7 | `SpawnHoldTest.test_a_hold_in_the_callers_scope_refuses`: pass | - | - |
