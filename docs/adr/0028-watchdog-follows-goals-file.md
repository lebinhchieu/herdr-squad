# 0028: The watchdog follows the goals file

Status: accepted. Supersedes the ticket-based idle test behind 0022 line 9 (the sleep reasons `all tickets passed`, `team idle with open tickets`); the reasons themselves stay.

## Context
The watchdog woke the Manager on every `passed` ticket and judged idleness from ticket states. A pass is the plan owner's business ([MSG-19]); the Manager heard it twice, or bypassed the Team Lead.

## Decision
- `<home>/goals.md` holds one row per PO request: `in progress`, `done` or `blocked` + reason. Only the Manager writes it ([START-19b], [FILE-6]).
- When nobody works and a goal is `in progress`, the watchdog nudges the Manager at 5 and 15 minutes; a `blocked` goal gets no nudge (amended by watchdog-blocked 01). When every goal is `done` it stops; `squad-watchdog ensure` restarts it.
- No goals file: ticket-based idle check as before.
- No `passed` wake. The Developer sends the plan owner `STATUS NN: passed <sha>`; the Team Lead tells the Manager only a goal done or blocked ([MSG-6]).
- Sleep-when-idle and the blocked-pane wake of 0022 are unchanged.

## Consequences
- The Manager is woken for an open goal, never for a ticket.
- A Manager who forgets to write a goal gets the old behaviour, not silence.
- Plugin 0.9.5; changelog v18.
- The Team Lead reports goal status to the Manager (nudge text of tl-wake-status), who alone writes `goals.md`.

Amended by 0030 (team-lead-always): the nudge goes to the scope's Team Lead; the goal's watchdog wakes the goal Manager only on `goals.md` events.

Amended by watchdog-blind 03: the Manager is not counted as working for the idle test (the idle spell, its nudges); `all_blocked`, `stop` and sleep still count every agent.

Amended by 0037 (goal-watchdog-watches-cold-cache-only): a goal home sends no idle nudge; "when every goal is `done` it stops" is dropped (done means passed, not merged, and the Manager's cold cache needs the watchdog); the watchdog stops when every agent of its home's own roster is gone.
