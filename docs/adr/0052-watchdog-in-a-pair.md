# 0052: In a pair the watchdog only respawns, unless sleep mode is on

Status: accepted (Chieu, 2026-12-28). Amends ADR 0037 (the goal-home fallback) for pair scopes (ADR 0048).

Seen in: a product goal, 2026-12-28. Six pair scopes each got `nobody has worked for 20 minutes` while the Manager and its subagents worked.

## Context
- A pair's workers are the Manager and its subagents. The idle spell leaves the Manager out, and herdr lists no subagent, so a pair always looked idle.
- The spell never ended, so the one fallback per spell was spent on the false alarm and a real stall sent nothing.
- With sleep-when-idle on, an idle Manager waiting for a subagent counted as a quiet machine, and the PC could suspend during a build.

## Decision
- A pair scope gets no idle nudge, blind note or fallback. The Manager's cold-cache prompt and lazy respawn stay.
- Only while sleep-when-idle is on, the Manager's watchdog sends it one reminder when it is idle with no running subagent for the sleep time (5 minutes) and a ticket waits. The suspend then waits for a new quiet time.
- The next reminder needs a task event, another ticket status or a subagent run since, so a stalled pair cannot keep the PC awake.
- For the sleep, an idle squad agent of any team with a running subagent counts as working.

## Consequences
- With sleep off, a stalled pair sends nothing: Chieu is at the computer and sees it.
- A subagent counts as running for at most 30 minutes after its last transcript line (`SUBAGENT_QUIET_S`).
- A lone pair still starts no watchdog by itself; `sleep on` or a manual resume starts it.
