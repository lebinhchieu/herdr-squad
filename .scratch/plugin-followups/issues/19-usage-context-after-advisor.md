# 19 squad-usage doubles the context after an advisor call

Status: ready-for-agent
Blocked by: none
Aim: Show the real context size after an advisor call
Estimate: 45m
Depends on: none

Source: scope autoswitch-respawn, Token Coach plugin proposal 1; cause confirmed on a transcript 2026-12-11.

## Problem
On a turn that calls the advisor, the top-level `usage` adds up both passes of the main model. `read_session` in `bin/squadtranscript.py` uses that sum as the context, so the turn reads about twice its real size.

| Turn (Coach session a26f5f22) | Pass 1 | Pass 2 | Shown | Real |
|---|---|---|---|---|
| first advisor call | 54,738 | 57,170 | 111,908 | 57,170 |
| second advisor call | 95,137 | 96,231 | 191,368 | 96,231 |

| Reader of the number | Effect |
|---|---|
| `squad-usage --check` | `fresh` may fire too early |
| `bin/squad-manager-guard` | shows too large a context |
| `bin/squad-watchdog` `last_turn` | cold-cache limit met too early |
| Coach peak tables | peaks up to twice too high |

## Change
In `read_session`, when `usage.iterations` holds more than one `message` entry, take `ctx` from the last one (input + cache read + cache creation). An `advisor_message` entry is the advisor's own context and never counts. Output and cache-write totals stay as they are: those tokens were really spent.

## AC
- AC1: a fixture turn with iterations `message`, `advisor_message`, `message` gives `ctx` = the last `message` entry.
- AC2: a turn with no `iterations`, or with one, gives the same `ctx` as today.
- AC3: `out` and `write` of the AC1 turn are unchanged.

Extend `tests/test_squadtranscript.py`; no new file.
Files: `bin/squadtranscript.py`, `tests/test_squadtranscript.py`.

## Comments

- 2026-12-11 Tech Lead (ANSWER 19): AC4, the `squad-usage` `start` and `1st act` columns use the same context rule; Files add `bin/squad-usage`, `tests/test_squad_usage.py`.
