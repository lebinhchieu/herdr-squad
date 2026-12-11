# 0043: A team moves between accounts together, behind a hold

Status: accepted. Relates to 0042 (switch by respawn) and 0033 (the watchdog respawns roles); neither text changes.

## Decision
- `cautoswitch` moves the squad agents of a workspace as one team: ask all to save notes and hold, wait for the busy and the blocked ones, then give the go, idle members first.
- A hold is a file in the home with an expiry. While it is active the watchdog sends nothing and respawns nobody, and `squad-spawn` starts no new agent (a respawn of a name the hold does not list goes on, which is how the sleep pass restarts agents).
- The sleep pass uses the same hold while agents save notes, for at most 10 minutes. It asks only agents whose herdr name and session both match a roster row, so `squad-respawn <name>` never replaces another session.
- A hold has an expiry (15 minutes, refreshed each pass), so a dead writer cannot block a team.

## Alternatives rejected
Moving agents one at a time (they cannot message across accounts); one session list across accounts; no sleep while a ticket is open (a stuck team must still let the PC sleep).
