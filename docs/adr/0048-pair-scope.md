# 0048: A small lone scope runs as a pair; when unsure, a role stays out

Status: accepted (Chieu, 2026-12-22: "do your best to optimize the squad"; the pair and its limits are Claude's proposal). Overrides ADR 0030 for pair scopes only; every other scope keeps its Team Lead.

Seen in: product scopes since 2026-11-21: the Team Lead is 11% of spend, more than the Manager (7%).

## Context
- Benchmark (`.scratch/squad-evaluation/benchmark-results.md`): a Developer plus one fresh reviewer matched the full squad on 3 small tickets for less money, and left more medium defects on 3 medium ones. Both worked from tickets the squad had already planned.
- Every session starts by writing its context to the cache (median 39k tokens). Turns above 300k context are 4% of spend, so the 600k respawn line is not where the money goes.

## Decision
- A lone scope with at most 3 small tasks, one repo, no risk flag, no screen change and clear AC runs as a pair ([SIZE-25]): the Manager plans, and its own subagents build and review. No Team Lead, Coach or other session.
- The reviewer's verdict is recorded with `squad-task` in the `evidence` slot, so `squad-merge-check` and the merge gate work unchanged. Merge still asks Chieu.
- A late signal, a second `FAIL` on a task or a fourth task turns the scope into a normal team ([SIZE-27]).
- For every scope: when unsure, a role stays out and is added on a late signal ([SIZE-13]). A risk flag still adds its roles.

## Consequences
- `squad-path-guard` lets a subagent of the Manager write in the squad's own worktrees; the Manager itself still may not. Its settings allow `git add`, `git commit`, `squad-task` and `squad-evidence`. That the Manager does not commit itself is a rule (SAFE-5, SAFE-6), not a check.
- The Manager records the pass, so an honest record rests on SIZE-26 step 7.
- A role that was needed may join late, and its first job is then to check work already built ([SIZE-16]).
- Auto-switch is off in a workspace with an open pair (ADR 0043, amendment 2026-12-29).
- Not measured: no run has used this path yet, and Chieu wants no new benchmark. Revert if a high defect gets past a pair's reviewer.

## Alternatives rejected
- Make `team-lead` removable: brings back the 31 Manager-twin rules ADR 0030 removed.
- A pair for medium tickets: more medium defects in the benchmark.
- A lower respawn line: little to gain, see Context.
