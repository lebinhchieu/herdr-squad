# 0051: The watchdog names the next step and who owes it

Status: accepted (Chieu, 2026-12-22: "do idea 3, 4"). Amends ADR 0037 for scope homes. Needs ADR 0050: it reads the state the commands record.

Seen in: a document scope, 2026-12-22. The Team Lead was nudged at 5 and 15 minutes about two tasks that both waited on Chieu. Nothing told Chieu.

## Decision
- `squadtask.next_step` says what an open task waits for: a QA with no verdict, the Developer after a `FAIL`, the Team Lead for a task nobody has, another task, or Chieu (an open inbox item, or a block the Team Lead or Manager raised).
- The switch is per scope: `squad-watchdog dispatch on|log|off`.
- `log` is the default. The nudge goes to the Team Lead as before and now ends with `Next: <task> <what> (<who>)`; the log says whom `on` would have prompted.
- `on`: at 5 minutes the idle agents that owe a step are prompted themselves. The Team Lead is nudged for its own steps, and when an agent is gone, blocked or not reached. Nothing is sent when every task waits on Chieu. The 15-minute nudge goes to the Team Lead as before. At 30 minutes Chieu gets one desktop notice per idle spell.
- A scope with no task events gets the old nudge.

## Consequences
- Log first, because a wrong state would send wrong work. Turn it on for one scope once its `dispatch (log only)` lines read right.
- It respawns nobody: the Team Lead decides that. The notice is on the desktop, not on a phone.
- Since 6 December none of the 6 product stalls over 30 minutes had a task waiting to be picked up, so the gain is mostly fewer useless nudges and the notice, not shorter stalls.

## Alternatives rejected
- On by default: no live run yet.
- Respawn the owner after a second silence: it can kill work the watchdog cannot see.
