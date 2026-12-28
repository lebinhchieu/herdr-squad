# 27 The watchdog fits a pair scope

Status: done (0.13.2)
Blocked by: none
Aim: No false idle message while a pair works
Seen in: a product goal outside this repo, 2026-12-28: six pair scopes each got `nobody has worked for 20 minutes` while the Manager's subagents worked.

## AC
1. Sleep mode off: a pair scope gets no idle message; the Manager's cold-cache lazy respawn still runs.
2. Sleep mode on: no reminder and no suspend while the Manager works or a subagent of it runs.
3. Sleep mode on, pair stalled: one reminder to the Manager, then the PC sleeps if nothing moves.
4. Team scopes keep their nudges and fallback.

Decision: `docs/adr/0052-watchdog-in-a-pair.md`.

## Known limits
- A reminder can still land in the Manager's prompt while Chieu types (not changed here).
