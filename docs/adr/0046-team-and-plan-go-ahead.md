# 0046: Team and plan go ahead with a notice

Status: accepted (Chieu, 2026-12-21, evaluation answer 4). Overrides the ADR 0035 line "any team, plan or scope change still ask" for team and plan; the rest of 0035 is unchanged.

## Context
The outside evaluation (`.scratch/squad-evaluation/`) found coordination at 28% of spend and Chieu stopped at both ends and in the middle of each scope. Asked which routine gates may go ahead without him, Chieu chose "team, plan and closing a scope". Closing a passed scope already goes ahead (0035).

## Decision
- The team and the plan go ahead, at the scope's start and at every later change. The Manager sends one `read` item, `[info] <scope> team: <roles>; say undo` or `[info] <scope> plan: <what changed>; say undo`, and carries on.
- A plan change is a task added, split, dropped or reordered inside the scope's brief and AC.
- Adding a Designer or an Architect goes ahead too (`squad-team add` no longer needs `--po-ok`; the flag is still accepted). The product, data and irreversible choices they bring still ask Chieu, as before.
- Still ask: merge, push, deploy; a scope outside the agreed plan, a goal's split into scopes; any product, data or irreversible choice.
- Undo is the Manager's, on Chieu's word "undo" in chat: a team change runs the reverse `squad-team` command and respawns as it prints; a plan change restores the previous plan from the iteration file.
- With `away` set nothing changes ([ITER-17]).
- Rejected: team and plan only, keep asking for the scope close (the recommendation; Chieu chose wider); keep asking for everything (status quo).

## Consequences
- A wrong team or plan can run until Chieu reads the notice. The notice, undo and the check-in bound the cost.
- Rules ITER-1, ITER-17, ITER-19, SIZE-1, SIZE-13, START-3 and START-19 change. `squadteam` drops the `--po-ok` refusal.
