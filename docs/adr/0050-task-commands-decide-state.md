# 0050: Commands decide task state; messages only notify

Status: accepted (Chieu, 2026-12-22: "do idea 3, 4"). Amends ADR 0021 and LC-27 ("gates warn, never block") for `squad-task handin`, `pass` and `fail`; extends ADR 0034.

Seen in: a document scope, 2026-12-22. Its three tasks had no commit, the `HANDIN` messages recorded nothing, and the Team Lead recorded all three by hand on one unrelated commit. Before 20 November, 10% of product hand-ins named no commit; since 6 December, 3%.

## Decision
- `squad-task handin NN --sha S` finds the commit (the current folder, `--repo`, else the scope's worktrees), runs the evidence check, records the hand-in and prints who gets which text. `--files` is for a task with no commit: its id is a hash of the files in the task's folder. Once it passed, `squad-task merged NN` closes it: there is no merge for the hook to record.
- `squad-task pass|fail NN --sha S` records the verdict. A `PASS` must name the current hand-in and come from the checker itself, never from a Developer; after `--files`, a changed file refuses it.
- A refused command writes nothing and exits 1. `--force` records it anyway, with the old warnings.
- A message whose state was recorded by the command adds nothing. A message sent without the command is still read as before, so a forgotten command loses nothing. One case is new: a `HANDIN` that names no commit is refused, and the refusal names the command.
- In a pair, a hand-in never fills the `evidence` slot by itself; only the reviewer's verdict does ([SIZE-26]).

## Consequences
- The command cannot send the message (SendMessage is a tool of the session), so the agent still sends the printed text.
- The checks bind an agent that follows the rules; they are no security boundary (`--by`, `--force` and the environment can be set by hand).
- A commit already on the project's checked-out branch only warns (W10): a project may work there on purpose.
- Tests cover it; no live scope has used it yet.

## Alternatives rejected
- Refuse every message without a command: one bug in the command would stop a whole team.
- Drop the message parser now: squads pinned to older rules, and a forgotten command, still need it.
