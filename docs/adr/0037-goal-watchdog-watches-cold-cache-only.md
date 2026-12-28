# 0037: The goal watchdog watches the Manager's cold cache only

Status: accepted (Chieu, 2026-11-29). Amended by 0051 (a scope's nudge names the next step; `dispatch on` prompts its owner). Amends 0028 (nudge the Manager for an open goal) and 0030 (the goal's watchdog wakes the goal Manager on `goals.md` events). Amended by 0052 (pair scopes).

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
A scope's Team Lead sat idle for 7.7 h (game-balance, scope baltune3) because its scope watchdog read every ticket status as unknown, so no idle spell ever began there, and the goal watchdog, which saw the spell, may not nudge (above). The rules below close the gap and keep the rest of this ADR.
- **Unknown status waits.** A ticket waits when it has not passed (event store; a `passed`/`done`/`merged` status; a `merged` event) and its status is open or unknown (no readable `Status:` line). A scope whose tickets all lack a status therefore starts an idle spell, logs `blind` once per spell, and is nudged at 5 and 15 minutes like any other. `Status:` is read with optional markdown (`**Status:** ready`, `- Status: ready`) in the first 30 lines.
- **Goal-home fallback.** When a goal watchdog's own idle spell has lasted 20 minutes (`FALLBACK_MIN`), it sends ONE message per scope and spell to the Team Lead of each scope that has a waiting ticket and whose watchdog sent no nudge since the spell began (read from that scope's `watchdog.log`: a `nudge ... sent:` or `blind ... sent:` line). The goal Manager gets it, once for all such scopes, when a Team Lead is absent or its pane is `blocked`. The log line is `fallback 20 min to <target> (<scopes>)`.
- **Unchanged.** The goal home still sends no 5 and 15 minute nudge, and a goal that waits on Chieu with no waiting ticket in any scope is never nudged (the reason for this ADR). Nothing goes into a `blocked` pane (held, retried on a later pass), and the watchdog never reads or approves a prompt.

## Amendment 2026-12-16: nothing that can move, no nudge
In the versioning-review scope 3 of 4 nudges named a design file (`00-*`) or a passed task, and two fell while Chieu held the next step. The rules below keep the 2026-12-06 amendment (a ticket with no `Status:` still waits) and cut the nudges that cannot move anything.
- **Not a ticket, never waits.** A numbered file is no ticket when its number is `00` (the design file), or it has no `Status:` line and no `## AC` heading. `squadtickets` marks such a row `ticket: false`; the watchdog leaves it out of the snapshot. A scope holding only `00-tech-design.md` opens no idle spell; a ticket with `## AC` and no `Status:` still waits and still logs `blind`.
- **Silent while the Manager's pane is `blocked`** (a prompt waits on Chieu). The 5 and 15 minute nudge, the blind note and the goal-home fallback are held, not dropped: the key stays free and the nudge comes once the pane is free and the team is still idle.
- **Silent on an unanswered escalation only when it holds all the waiting work.** An open `answer` item of the scope's inbox silences the nudge when its `Blocks:` text names every waiting ticket (words split on space `,` `;` `/`, `03` and `3` are one). One that names only some of them, or nothing, leaves the nudge on: the other tickets can still move. We rejected "any open escalation silences" for that reason, and the same reason as above for reading the inbox in 0037: open items alone do not say whether work remains, so the item must name the work.
- **One log line per spell and reason** says why: `nudge 5 min silent: Manager <name> is blocked (waiting on Chieu); ...` or `... silent: escalation E3 holds all waiting work; ...`.
- **Unchanged:** the cold-cache pass, the 10-minute `WAKE blocked` of a blocked pane and the other wake events are not silenced.
