# 02 A nudge that failed to send is due again

Status: done
Blocked by: none
Aim: an idle team still gets its nudge after a send fails once
Estimate: 1h
Depends on: none

## Why
`bin/squad-watchdog:617-618` marks the minute in `st["nudged"]` when the event is made. At :1234 `ok, why = send(target, text)` only logs `NOT sent` on failure. The mark stays, so that nudge never goes out for this idle spell. The held branches at :1219, :1225 and :1228 do clear the mark, which shows the intended pattern.

## Technical AC
- T1 When `send` returns not ok, the minute is removed from `st["nudged"]`, as the held branches do, so the next pass tries again.
- T2 Retries stop after 3 failed sends of one minute mark in one idle spell. The log says `nudge <m> min to <target>: given up after 3 failures` once.
- T3 The `NOT sent` log line is unchanged.
- T4 Tests: one case in `tests/test_squad_watchdog.py` with a fake `send` that fails once and then succeeds: the second pass sends. Run that file, plus the `grep -rl 'NOT sent' tests/` hits.

Files: `bin/squad-watchdog`, `tests/test_squad_watchdog.py`. The module docstring names the retry.

## Comments
- 2026-12-21: built on branch `squad-eval-fixes` (uncommitted), as written. `NUDGE_TRIES = 3`; state key `nudge_fails`, reset with each idle spell. Tests: test_squad_watchdog (154) OK.
