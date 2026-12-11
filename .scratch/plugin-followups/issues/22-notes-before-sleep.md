# 22 Save notes before the computer sleeps

Status: ready-for-agent
Blocked by: 19, 21
Aim: Save notes before the computer sleeps
Estimate: 2h 30m
Depends on: 19, 21

Source: tickets 05 and 04 (sleep half only).

## Problem
Sleep-when-idle suspends the PC at once, so agents with a large context lose their cache and may have no notes.

```diagram sleep due
quiet 5 min, switch on
  ▼
sleep.hold in every squad home
  ▼
ask large agents to save notes
  ▼
notes saved: lazy respawn each
  ▼
all done, or 10 min: suspend
```

## Change
In `bin/squad-watchdog`, a due sleep first runs a notes phase. The switch stays on during it and goes off at the suspend, as today.

- **Found agents:** every agent in `herdr agent list` (whole machine) whose session id is the `Session` of a row in a scope or goal `roster.md` of a `.claude/squads/` above its `cwd`. Any other session is left alone.
- **Asked:** found, `idle` or `done`, no background shell, context above the cold-cache limit (50k, `SQUAD_WATCHDOG_COLD_CTX`).
- **Skipped**, one log line each: blocked; out of quota (last main-thread assistant record has `isApiErrorMessage: true` and `error: "rate_limit"`); its home has an active `switch.hold`; small context.
- Nobody to ask: suspend at once.
- **One owner:** before the phase, a watchdog that finds an active `sleep.hold` with another `owner`, in its home or a found home, does nothing (no prompt, no suspend; its switch stays on). So a dead owner is replaced when its hold expires.
- **At the suspend** the owner also turns off `watchdog.sleep` in every found home where it is on: one sleep, not one per home.
- **Hold:** write `sleep.hold` (`names: []`, `owner` = this home, `until` now + 900, refreshed each pass) in every home with a found agent, and in this home. Remove all before the suspend call and on abort.
- **Prompt**, once each, starts `SLEEP: `: write `<home>/roles/<name>.notes.md` now (NOTE-1), one turn, nothing else; you are restarted afterwards. Add `SLEEP: ` to the prefixes that ticket 18's new-work test ignores.
- **Saved** (notes newer than the prompt, agent not working): `squad-respawn <name> --lazy` with that home's `SQUAD_DIR` and `SCOPE_DIR` / `GOAL_DIR`, and `HERDR_WORKSPACE_ID` = the agent's `workspace_id` (else the new pane opens in this watchdog's workspace). Skip if the roster's session changed.
- **Suspend** when no asked agent is left, or 600 s after the first prompt (`SQUAD_WATCHDOG_SLEEP_NOTES_S`). Log who did not save.
- **Abort** (no suspend, quiet time starts again): the switch goes off; an agent that was not asked works or has a background shell; an asked agent, not yet respawned, has new work (18's test).
- **The pass where sleep falls due** sends no nudge and no cold prompt.
- Open tickets do not hold the sleep.

## AC
- AC1: sleep due, one agent over 50k in each of two squads: one `SLEEP: ` prompt each, naming its notes file; no suspend yet.
- AC2: both write notes: one `--lazy` respawn each with its own squad's dirs and workspace id, then one suspend, switch off.
- AC3: one never writes: suspend 600 s after the first prompt, not before; no respawn for it.
- AC4: blocked, rate-limited, small-context, non-squad and switch-held agents get no prompt; with nobody else, suspend at once.
- AC5: during the phase this home sends no nudge, wake or `COLD CACHE`; `sleep.hold` is in each squad home and is gone when the suspend command runs.
- AC6: an agent that was not asked turns `working`: no suspend, no `sleep.hold` left; the same for the switch going off.
- AC7: two homes with sleep on, due one pass apart: one phase, one prompt and one respawn per agent, one suspend, both switches off.
- AC8: the passed sha of ticket 19 is an ancestor of HEAD (HANDIN quotes `git merge-base --is-ancestor`).

## Behaviour
- B1: replay with `tick --now` on two temp squads, stubbed `herdr`, `SQUAD_WATCHDOG_SLEEP_CMD` writing a marker file: quote the `watchdog.log` lines from "sleep due" to the suspend.
- Every test and replay sets a suspend stub. No real suspend.

Files: `bin/squad-watchdog`, `tests/test_squad_watchdog.py`, `bin/squadboard_agents.py` (opt-in only: with `sel["ids"]`, `fetch` / `parse_herdr` rows also carry `workspace_id` and `session` = `agent_session.value`, each when a non-empty string; without it the rows are as today). Also run `tests/test_squadboard_agents.py` and `tests/test_squadboard_inbox.py`.
SQ-10: also run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` and quote the result.

## Comments
