# Evidence: 18 The watchdog restarts an agent that is busy again

## Behaviour

Code sha `3a6e1607` (base `29e4b088`). A pending cold-cache prompt now records the session it was sent to (`session` in `watchdog.cold.json`). The pass drops it when the roster names another session, or that session got another prompt since. How to check: `python3 -m unittest discover -s tests -p test_squad_watchdog.py`.

| AC | Test in `ColdCacheTest` | Result |
|---|---|---|
| AC1 | `test_a_prompt_for_another_session_is_dropped` | pass; fails on base |
| AC2 | `test_the_prompt_itself_and_the_notes_turn_are_not_new_work` | pass (guard: base respawns too) |
| AC3 | `test_a_pending_entry_without_a_session_is_dropped` | pass; fails on base |
| AC4, AC5 | `test_new_work_in_the_same_session_drops_the_prompt` (`queued` False, True) | pass; both fail on base |

"Fails on base": the new test file run against `bin/squad-watchdog` of `29e4b088` gave 4 failures (AC1, AC3, AC4, AC5) in 128 tests.

**B1: the diagram replayed.** `squad-watchdog tick` on a temp home and temp `CLAUDE_CONFIG_DIR`, a `PATH` stub for `herdr`: prompt at 00:30 UTC (07:30 +07, idle 407 min), then a new Manager session with notes saved at 01:33, tick at 01:34. `watchdog.log`, cold-cache lines:

```
2026-12-11T00:30:00Z cold-cache: prompted t-mgr-s1 (1/2, ctx 120k, idle 407 min)
2026-12-11T01:34:00Z cold-cache: stale prompt dropped t-mgr-s1 (new session)
```

No `respawned lazy` line. The same replay on a copy of the base watchdog, with `squad-respawn` stubbed too, ends in `cold-cache: respawned lazy t-mgr-s1`.

**Live data (REV-5a).** `new_work`, read-only, on the transcripts of this scope's 5 roster sessions: no error, True from the session start, False from now.

**Tests on `3a6e1607`** (the later commit adds only `.scratch` files), `PYTHONDONTWRITEBYTECODE=1`, `discover -s tests`, one file at a time:

| File | Result |
|---|---|
| `test_squad_watchdog.py` | 128 OK |
| `test_squad_start.py` | 60 OK |
| `test_squad_spawn.py` | 139 OK |
| `test_squadtickets.py` | 23 OK |
| `test_squad_log_message.py` | 24 OK |
| `test_squadcommands.py` | 9 OK |
| `test_squadtask.py` | 22 OK |
| `test_windows_safe.py` (SQ-10) | 14 OK |
| `test_utf8_helpers.py` (SQ-10) | 14 OK |
| `test_instructions.py` (SQ-10) | 16 OK |

No real respawn, suspend, account switch or herdr prompt in any check. A running watchdog was not restarted; it gets the fix when the plugin it runs from is updated.

## Review

Fresh-context review (sonnet, high) of `b6ee2dbf..3a6e1607`: no blocking or medium finding; AC1-AC5 proven. Table in `## Checks`.

| # | Finding | Outcome |
|---|---|---|
| 1 | Low: after a "new work" drop with no new turn kept (only a `<synthetic>` API-error reply) and herdr still `idle`, the same pass prompts again | not changed: the ticket says the pass goes on as with no pending prompt; it needs new work that left no kept turn, and the prompt count restarts at 0 as for a new spell |
| 2 | Low: an `OSError` from `read_lines` ends that tick's cold pass (`pass failed`), the next tick retries | not changed: `last_turn` has the same exposure |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_a_prompt_for_another_session_is_dropped`: OK | - | - |
| AC2 | `test_the_prompt_itself_and_the_notes_turn_are_not_new_work`: OK | - | - |
| AC3 | `test_a_pending_entry_without_a_session_is_dropped`: OK | - | - |
| AC4 | `test_new_work_in_the_same_session_drops_the_prompt` (`queued=False`): OK | - | - |
| AC5 | the same test (`queued=True`): OK | - | - |
| B1 | the replay in `## Behaviour`: `stale prompt dropped`, no `respawned lazy` | - | - |
