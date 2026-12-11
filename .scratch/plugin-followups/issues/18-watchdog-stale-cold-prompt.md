# 18 The watchdog restarts an agent that is busy again

Status: ready-for-agent
Blocked by: none
Aim: Stop the watchdog from acting on an old notes request
Estimate: 1h
Depends on: none

Source: scope autoswitch-respawn, 2026-12-11, seen live on its Manager and Team Lead.

## Problem
A cold-cache prompt stays pending in `watchdog.cold.json` after the session it was sent to is gone. When a new session of the same agent saves its notes, the watchdog takes them as the answer and restarts an agent that is working again.

```diagram seen on 2026-12-11 (+07)
07:30 prompt sent, agent idle 407 min
  ▼
by 08:09 all agents gone, watchdog stops
  ▼
08:29 new Manager session starts
  ▼
08:33 notes saved, watchdog starts again
  ▼
08:34 restarted 1 min after work [fail]
```

## Cause
`bin/squad-watchdog`, `cold_cache_pass` (same in 0.11.8 and on main acd725d). While a prompt is pending the pass sets `turn = None` and skips the idle (55 min) and context (50k) checks. It then compares only the notes' mtime with `prompt_ts`. The entry does not record which session was prompted.

## Change
- Store the session id with the prompt. When the roster's session for that name differs, drop the pending entry and start a new spell.
- Decide in the design notes: the same session may also take new work after the prompt. Its notes turn is itself a new turn, so "any turn after `prompt_ts`" is not a usable test.

## AC
- AC1: a prompt is pending for session A; the roster now names session B, with fresh notes and a recent turn: no respawn, and the pending entry is gone.
- AC2: a prompt is pending for session A, A writes its notes: still one `--lazy` respawn, as today.
- AC3: an old `watchdog.cold.json` entry without a session id raises no error and causes no respawn.

Extend `ColdCacheTest` in `tests/test_squad_watchdog.py`; no new file.
Files: `bin/squad-watchdog`, `tests/test_squad_watchdog.py`.

## Comments
