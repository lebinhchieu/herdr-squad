# 0037: The goal watchdog watches the Manager's cold cache only

Status: accepted (Chieu, 2026-11-29). Amends 0028 (nudge the Manager for an open goal) and 0030 (the goal's watchdog wakes the goal Manager on `goals.md` events).

## Context
A goal Manager waiting on Chieu (nothing else to do) was nudged at 5 and 15 minutes. Each nudge costs a turn and the Manager has nothing the watchdog can read to say "I wait". Tracking open inbox items does not help: the inbox can be non-empty while work remains.

## Decision
There are two kinds of watchdog, one per home:
- **Goal home (the goal Manager):** cold-cache pass over its own roster only. No idle nudge, no blind note.
- **Scope home (the pod):** cold-cache pass and idle for every roster agent. Idle nudges and the blind note go to the scope's Team Lead, the Manager as fallback when the Team Lead is absent or blocked (as in 0030).
- A watchdog stops when every agent of its home's OWN roster (the Manager included) is gone or retired: at once through `squad-watchdog stop --if-pod-gone`, which `squad-retire` calls, or after a 30-minute grace (`SQUAD_WATCHDOG_POD_GONE`). A goal home's own roster is the goal Manager, so its scopes do not count. `squad-spawn` starts it again (`ensure`).
- Passed tickets do not stop it: passed is not merged, and the Manager's cold cache still needs the watchdog. The goals-all-done stop of 0028 is dropped (Chieu, 2026-11-29): `done` means passed, not merged, and the inbox tells Chieu what waits on them.
- `stop` writes the running pid to `watchdog.stop` and clears the beat; the process sees it within a second and returns, so its herdr tab closes. `run` claims the home (beat, pid) before its first pass and a second process leaves.

## Consequences
- A goal home sends no idle nudge. A scope inside a goal still falls back to the goal Manager when its Team Lead is absent or blocked; Chieu accepted that and the other Manager wake cases (Team Lead nudge text naming open goals, unsent and nothing-open messages, the blocked Team Lead wake).
- Tests that expected the goal Manager as a nudge target now expect no nudge.

## Amendment 2026-12-06: the fallback, and a scope is never silent
A scope's Team Lead sat idle for 7.7 h (game-balance, scope baltune3) because its scope watchdog read every ticket status as unknown, so no idle spell ever began there, and the goal watchdog, which saw the spell, may not nudge (above). Chieu reported it; the rules below close the gap and keep the rest of this ADR.
- **Unknown status waits.** A ticket waits when it has not passed (event store; a `passed`/`done`/`merged` status; a `merged` event) and its status is open or unknown (no readable `Status:` line). A scope whose tickets all lack a status therefore starts an idle spell, logs `blind` once per spell, and is nudged at 5 and 15 minutes like any other. `Status:` is read with optional markdown (`**Status:** ready`, `- Status: ready`) in the first 30 lines.
- **Goal-home fallback.** When a goal watchdog's own idle spell has lasted 20 minutes (`FALLBACK_MIN`), it sends ONE message per scope and spell to the Team Lead of each scope that has a waiting ticket and whose watchdog sent no nudge since the spell began (read from that scope's `watchdog.log`: a `nudge ... sent:` or `blind ... sent:` line). The goal Manager gets it, once for all such scopes, when a Team Lead is absent or its pane is `blocked`. The log line is `fallback 20 min to <target> (<scopes>)`.
- **Unchanged.** The goal home still sends no 5 and 15 minute nudge, and a goal that waits on Chieu with no waiting ticket in any scope is never nudged (the reason for this ADR). Nothing goes into a `blocked` pane (held, retried on a later pass), and the watchdog never reads or approves a prompt.
