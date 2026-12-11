# Evidence: 19 19 squad-usage doubles the context after an advisor call

## Behaviour

Sha 06a1db36 (base 29e4b088). CLI change, so no screenshots.

| AC | Evidence |
|---|---|
| AC1 | `test_read_session_takes_ctx_from_the_last_message_pass_of_an_advisor_turn`: ctx 84215 (last pass), was 163243 before the fix |
| AC2 | same test: a turn with no `iterations` gives 112, with one `message` entry gives 222 (plain sums) |
| AC3 | same test: `out` 4359, `write` 5779, both still the top-level totals |
| AC4 (Tech Lead, ANSWER 19) | `test_start_and_act_ctx_of_an_advisor_turn_are_the_last_message_pass`: start 30k, 1st act 45k (summed they would be 59k, 89k) |

Live run, read-only (REV-5a):

- Turn `msg_011Chu9oDrPH3gJ2TNaqQfwM` of session d0a641c0: passes 79,028 and 84,215. Top-level sum 163,243, `read_session` gives ctx 84,215, write 5779, out 4359.
- `squad-usage --sessions plugin-mgr-team-switch`: base peak ctx 163k, branch 110k. start 51k, 1st act 72k, turns 22 are the same on both.

Tests on 06a1db36: test_squadtranscript, test_squad_usage, test_squad_usage_hook, test_squad_watchdog, test_squad_manager_guard, test_session_lookup, test_squadboard_active, test_squad_respawn, test_squadreport_collect, test_squadruntime, test_crlf_squad_files, test_hooks_json, test_templates, test_old_language_inventory, and for SQ-10 test_windows_safe, test_utf8_helpers, test_instructions: `Ran 457 tests`, `OK (skipped=2)`. No test added or changed a skip. Full suite not run.

## Review

Fresh-context review (`model: sonnet`, `effort: high`, no fork) of 29e4b088..8a30d7f2, then 06a1db36.

| Finding | Fix |
|---|---|
| No defect against AC1-AC3 or correctness | none needed |
| `squad-usage` `first_turns` still summed both passes for start and 1st act | fixed in 06a1db36 (shared `context_of`, AC4); the reviewer read that diff and found no defect |

- The reviewer did not run `test_squad_usage.py`; the Developer did (see Behaviour).
- The reviewer's own scan of transcripts was denied by the auto mode classifier and not retried. The Developer's earlier read-only run covers it: on the three advisor turns printed, top-level usage equals the sum of the two `message` passes.
- `bin/squadreport.py` token totals stay summed: they are spend (Tech Lead, ANSWER 19).

Follow-ups: none.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `python3 -m unittest test_squadtranscript`: OK, ctx 84215 | - | - |
| AC2 | same run: ctx 112 and 222 | - | - |
| AC3 | same run: out 4359, write 5779 | - | - |
| AC4 | `python3 -m unittest test_squad_usage`: OK, start 30k, 1st act 45k | - | - |
