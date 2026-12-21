# 07 Team and plan changes go ahead with a notice

Status: ready-for-agent
Blocked by: none
Aim: Chieu is stopped only for merge, push, deploy and new scopes
Estimate: 1h 30m
Depends on: none

## Why
Chieu's answer 4 (2026-12-21): team changes, plan changes and closing a scope go ahead without him, with a notice and an undo. ADR 0035 already does this for closing a passed scope and starting the next planned scope. It keeps "any team, plan or scope change still ask", so this needs a new ADR that overrides that part.

## Technical AC
- T1 A new ADR (next free number, e.g. 0046) overrides the "team, plan or scope change still ask" line of ADR 0035 for team and plan changes. Merge, push, deploy and starting a scope outside the agreed plan still ask. With `away` set nothing changes (ITER-17).
- T2 ITER-19 lists the two new routine gates: a team change (`squad-team add|remove`) and a plan change (task order, a task added or split inside the scope's AC). Each sends one `read` item: `[info] <scope>: <what changed>; say undo`.
- T3 Undo, on Chieu's word "undo": a team change runs the reverse `squad-team` command; a plan change restores the previous plan file from the iteration log.
- T4 Designer and Architect additions are included (Chieu did not exclude them). `squad-team add designer|architect` takes `--notice` in place of `--po-ok`. If Chieu wants those two kept as asks, set this ticket to `needs-info`.
- T5 `squad-process lint` passes. Tests: `grep -rl 'po-ok\|ITER-19' tests/` and run every hit.

Files: `docs/adr/00NN-team-and-plan-gates-go-ahead.md`, `templates/squad/process/iterations.md` (ITER-19), `sizes.md` line 136, `bin/squad-team`, tests the grep finds.

## Comments
