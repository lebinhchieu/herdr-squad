# 32 squad-report reads the task events

Status: done (0.14.2)
Blocked by: none
Aim: The report's numbers per task are right, so the Coach can judge rules on them
Seen in: four product scopes outside this repo, 2026-12-23 to 2026-12-31 (Coach plugin proposals): 2 passed tasks shown where the tracker had 9; 0 passed in two scopes with no QA; each task's work booked to the other task; one hand-in failed by both QAs counted as 2 returns. Asked for by Chieu, 2027-01-01.

## AC
1. A scope whose tasks pass by the evidence check shows them as passed, with a cost per passed task.
2. Work between a task's claim and its hand-in is booked to that task; a QA's work between a hand-in and its own verdict too.
3. One failed hand-in is one return, however many checkers fail it.
4. A scope with no task events gives the same report as before.
5. `squad-report status` says stale after a task event with no message.

Decision: `docs/adr/0014-squad-report-derives-from-transcripts.md`, addendum.

## Known limits
- An agent that works on two tasks at once is booked to the one it delivers first.
- A goal's rollup shows old numbers for a scope until that scope's report is rebuilt.
