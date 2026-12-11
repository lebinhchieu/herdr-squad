# 20 A held agent is left alone

Status: ready-for-agent
Blocked by: 18
Aim: Leave agents waiting for a switch alone
Estimate: 1h 30m
Depends on: 18

## Problem
A team that waits for a switch looks idle, so the watchdog prompts, nudges or respawns it, and a spawn starts an agent on the new account.

```diagram hold file, one per home
cautoswitch (21)   sleep pass (22)
  | switch.hold      | sleep.hold
  ▼                  ▼
bin/squadhold.py reads both
  ▼                  ▼
watchdog: silent   squad-spawn: refuses
```

## Change
Contract (21 and 22 build on it):

| Item | Value |
|---|---|
| Files | `<home>/switch.hold`, `<home>/sleep.hold` |
| Content | JSON `{"until": <epoch s>, "names": ["<agent>", ...]}` |
| Active | a JSON object whose `until` is a number above now |
| Not active | missing, unreadable, not JSON, no number, past |
| `names` | agents that may not respawn yet |
| `owner` | optional string: the home of the writer; `squadhold` returns it (22 uses it) |
| Writers | 21 writes `switch.hold`, 22 writes `sleep.hold` (temp file, then rename) |

- New `bin/squadhold.py`: the only reader, for the watchdog and `squad-spawn`.
- Watchdog: held = the home has an active hold; for a goal home, also any of its scopes. While held:
  - cold pass: no prompt, no respawn, no "nothing open" notice; each pending entry loses its `prompt_ts`;
  - no idle nudge, `WAKE`, fallback, blind or unsent message; nothing is marked as sent, so what is still due goes out after the hold;
  - the sleep decision does not change;
  - one log line when a hold starts and one when it ends, each starting `hold: `.
- `squad-spawn` checks the target home and the caller's `SCOPE_DIR` and `GOAL_DIR`. An active hold in any of them: exit 2 before any herdr call or file write, with `account switch or sleep hold (<file>): spawn <name> after it ends`. Exception: `SQUAD_RESPAWN` is set and `<name>` is in no active hold's `names`.
- `squad-respawn` needs no change: its rollback renames the old pane back.
- No hold file = behaviour of today (the Windows `cautoswitch` copy writes none).

## AC
- AC1: active hold, an agent idle 56 min with 120k context: no `COLD CACHE` prompt and no respawn.
- AC2: a pending prompt, then a hold, then notes written; the hold file is removed: no respawn from those notes.
- AC3: active hold, team idle 15 min with a waiting ticket: no nudge; after the hold ends the due nudge is sent.
- AC4: `switch.hold` that is missing, past or not JSON: the cold prompt is sent as today.
- AC5: `squad-spawn` with an active hold in the target home: exit 2, no herdr call, `roster.md` unchanged.
- AC6: with `SQUAD_RESPAWN=1`: a name not in `names` spawns; a name in `names` gets exit 2.
- AC7: an active hold only in the caller's `SCOPE_DIR`: exit 2.

## Behaviour
- B1: `squad-watchdog tick` on a temp home with a hold and a stubbed `herdr`: quote the `hold: ` log line and the sent list (empty).
- B2: `squad-spawn --dry-run` on that home: quote the refusal and the exit code.

Files: `bin/squadhold.py` (new), `bin/squad-watchdog`, `bin/squad-spawn`, `tests/test_squad_watchdog.py`, `tests/test_squad_spawn.py`.
SQ-10: also run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` and quote the result.

## Technical notes
- A scope pinned to an older plugin spawns with the old `squad-spawn`: no refusal there. Accepted.

## Comments
