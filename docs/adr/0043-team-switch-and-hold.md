# 0043: A team moves between accounts together, behind a hold

Status: accepted. Relates to 0042 (switch by respawn) and 0033 (the watchdog respawns roles); neither text changes.

## Decision
- `cautoswitch` moves the squad agents of a workspace as one team: ask all to save notes and hold, wait for the busy and the blocked ones, then give the go, idle members first.
- A hold is a file in the home with an expiry. While it is active the watchdog sends nothing and respawns nobody, and `squad-spawn` starts no new agent (a respawn of a name the hold does not list goes on, which is how the sleep pass restarts agents).
- The sleep pass uses the same hold while agents save notes, for at most 10 minutes. It asks only agents whose herdr name and session both match a roster row, so `squad-respawn <name>` never replaces another session.
- A hold has an expiry (15 minutes, refreshed each pass), so a dead writer cannot block a team.

## Alternatives rejected
Moving agents one at a time (they cannot message across accounts); one session list across accounts; no sleep while a ticket is open (a stuck team must still let the PC sleep).

## Amendment 2026-12-29: off while a pair is open
Decided by Chieu. A pair (ADR 0048) is for small tasks, so a scope that needs auto-switch should be a team.
- `cautoswitch` leaves a workspace alone while its Manager has an open pair scope: `mode: pair` and a task that has not passed. The default stays and no pane moves, a team in the same workspace included, because agents on two accounts cannot message each other.
- At the threshold one herdr notification asks Chieu to have the pair turned into a team ([SIZE-27]). Without an open pair auto-switch is on again at the next pass.
- Why not move the pair: herdr shows its Manager as `working` while a subagent runs, so the switch waited for a quiet moment that did not come for 66 and 123 minutes.
- Consequence: a pair that reaches 100% stops there until its account resets, it becomes a team, or Chieu runs `cswitch`.
