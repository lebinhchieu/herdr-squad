# Evidence: 05 05 Commit the follow-up tickets

## Behaviour

The three follow-up tickets are in the tracker, byte for byte as in `$SCOPE_DIR/tasks/tickets/`. They are not built. Docs only: no tests, no full suite (Chieu: E5 (b)), no version bump. The branch is this worktree's own, which started at `a0f0889`.

| Check | Result |
|---|---|
| `cmp` of `18-watchdog-stale-cold-prompt.md` with its source | rc 0 |
| `cmp` of `19-usage-context-after-advisor.md` with its source | rc 0 |
| `cmp` of `06-notes-path-gaps.md` with its source | rc 0 |
| `git diff --name-only a0f0889 HEAD` | only `.scratch/` paths |
| `git merge-base --is-ancestor a0f0889 HEAD` | rc 0 |

How to check: from the worktree, `cmp $SCOPE_DIR/tasks/tickets/<file> <copy>` for each of the three.

## Review

Fresh-context review (sonnet, high) of `a0f0889..3d31915`: no blocking findings.

| # | Finding | Outcome |
|---|---|---|
| 1 | Non-blocking: this task's ticket said `Status: ready`, not a triage label | fixed: `ready-for-agent`, as in ticket 04 |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| T1 | `cmp` of each of the 3 copies with its source: rc 0 | - | - |
| T2 | `git diff --name-only a0f0889 HEAD`: `.scratch/` paths only | - | - |
| T3 | `git merge-base --is-ancestor a0f0889 HEAD`: rc 0 | - | - |
