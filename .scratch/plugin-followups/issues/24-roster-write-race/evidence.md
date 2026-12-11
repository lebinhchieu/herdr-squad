# Evidence: 24 Two agents starting at once can lose a roster entry

## Behaviour

Sha a875a716 (base 974e80f3). CLI change, so no screenshots.

| AC | Evidence (`tests/test_squad_usage.py`) |
|---|---|
| AC1 | `test_set_session_waits_for_the_roster_lock`: roster unchanged and the call still running while the lock exists; id written within 5 s of the start once it is removed; mode 0640 kept |
| AC2 | `test_set_session_breaks_a_lock_nobody_removes`: exit 0 within the 10 s timeout, id written; one timed CLI call took 5.1 s |
| AC3 | the AC1, AC2, AC4 and AC5 tests: the folder holds only `roster.md` |
| AC4 | `test_set_session_retries_a_replace_a_reader_blocks`: `os.replace` raises once, called twice, id written |
| AC5 | `test_set_session_keeps_every_row_of_calls_waiting_on_a_left_behind_lock`: 40 runs in a row, all OK |

Left-behind lock, 12 calls started at once, scratch rosters (no agent touched):

| Code | Rows kept of 12, per run |
|---|---|
| ceb2a85b (ticket's first break rule) | 4, 4, 6, 8, 9 |
| a875a716, 10 runs | 12, 12, 12, 12, 12, 12, 12, 12, 12, 12 |
| a875a716, 5 runs of 20 calls | 20 of 20 in each |

No left-behind lock, 20 calls at once, 5 runs:

| Code | Rows kept of 20 | Failed calls per run |
|---|---|---|
| base 974e80f3 | 19, 19, 18, 17, 18 | 0, 1, 1, 2, 1 |
| a875a716 | 20, 20, 20, 20, 20 | 0 |

One-off checks:

- Lock that is a file, or a non-empty folder: exit 0 after 5 s, id written. The lock stays, as the ticket's Change says: one that cannot be removed is gone around (AC3 does not apply).
- Double fault, outside AC2 (left-behind lock and also a left-behind `roster.md.lock.break`): exit 0 after 10.1 s, id written, only `roster.md` left.
- `os.replace` always raising `PermissionError` (on ceb2a85b; `replace_roster` is unchanged since): raises after 5.0 s, roster unchanged, no temp file or lock.
- Live data (REV-5a): `--set-session` on a copy of this scope's `roster.md` changed only the one Session cell; mode 644 kept.
- Against base 974e80f3, the AC1, AC2 and AC4 tests fail.

Tests on a875a716, all `OK`: test_squad_usage (42). SQ-10: test_windows_safe (14), test_utf8_helpers (14), test_instructions (16). Also test_squadruntime (74), test_squad_spawn (139), test_squad_respawn (35), test_squad_usage_hook (20), test_squad_manager_guard (25), test_session_lookup (16), test_templates (8), test_hooks_json (7), test_crlf_squad_files (6), test_old_language_inventory (2). No test added or changed a skip. Full suite not run. Not run on Windows.

## Review

Two fresh-context reviews (`model: sonnet`, `effort: high`, no fork): 974e80f3..ceb2a85b, then ceb2a85b..a875a716.

| Finding | Fix |
|---|---|
| 1st: a left-behind lock and 12 calls kept 2 to 4 rows: all waiters timed out together and wrote unlocked | Tech Lead changed the rule (ANSWER 24, AC5); a875a716 |
| Developer, writing AC5: re-stat then remove was not enough (a0, a6 lost; 1 failure in 10 runs): a waiter removed the fresh lock another had just taken | a875a716: the re-stat and removal run behind a second `mkdir`, `roster.md.lock.break` |
| 1st, nit: a queued waiter could remove a live holder's lock | fixed by the new rule: the 5 s restarts on each holder |
| 1st and 2nd: no AC broken | none needed |

The `.break` guard is not in the ticket. It only makes "re-stats, removes it and takes the lock itself" safe for several waiters. A guard left by a killed waiter is removed 5 s later.

Follow-ups (no AC broken, not changed; Windows ones from reading the code):

- Windows: `os.replace` retries for 5 s, as long as the stale-lock wait. A reader holding `roster.md` that long could let a waiter break a live holder's lock. Possible fix: the holder touches the lock while it retries.
- Windows: one passing `PermissionError` from removing a left-behind lock counts as "cannot be removed", so that caller writes unlocked.
- Windows: if a reader holds `roster.md` over 5 s, `--set-session` fails, as the ticket says; `squad-spawn` (`set -e`) then stops after the agent has started.
- Windows: a read-only `roster.md` makes the replace fail, and the read-only temp file may stay.
- A missing squad folder now takes 5 s before `no table in ...`.
- A lock that something keeps touching, with no holder, restarts the wait for ever (the ticket's restart rule).

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `python3 tests/test_squad_usage.py`: OK, `test_set_session_waits_for_the_roster_lock` | - | - |
| AC2 | same run: `test_set_session_breaks_a_lock_nobody_removes`, exit 0 within 10 s | - | - |
| AC3 | same run: folder holds only `roster.md` after both tests | - | - |
| AC4 | same run: `test_set_session_retries_a_replace_a_reader_blocks` | - | - |
| AC5 | same run: `test_set_session_keeps_every_row_of_calls_waiting_on_a_left_behind_lock`, 40 of 40; 10 stale-lock runs 12/12 | - | - |
