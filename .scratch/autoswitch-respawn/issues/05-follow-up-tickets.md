# 05 Commit the follow-up tickets

Aim: Put the three follow-up tickets in the tracker
Estimate: 15m
Depends on: 04
Status: ready-for-agent

Chieu asked for these tickets (E6, calls 2 and 3); he works on them in another session.

Files: `.scratch/plugin-followups/issues/18-watchdog-stale-cold-prompt.md`, `.scratch/plugin-followups/issues/19-usage-context-after-advisor.md`, `.scratch/autoswitch-respawn/issues/06-notes-path-gaps.md`

## Change
On a new branch from a0f0889, copy the three files byte for byte; no other file changes but this task's ticket and evidence.

| From `$SCOPE_DIR/tasks/tickets/` | To |
|---|---|
| `18-watchdog-stale-cold-prompt.md` | `.scratch/plugin-followups/issues/` |
| `19-usage-context-after-advisor.md` | `.scratch/plugin-followups/issues/` |
| `06-notes-path-gaps.md` | `.scratch/autoswitch-respawn/issues/` |

This task's own ticket is `.scratch/autoswitch-respawn/issues/05-follow-up-tickets.md`, evidence in `05-follow-up-tickets/evidence.md`.

## AC
- T1: `cmp` of each copy with its source exits 0.
- T2: `git diff --name-only a0f0889 HEAD` lists only `.scratch/` paths.
- T3: `git merge-base --is-ancestor a0f0889 HEAD` exits 0; HANDIN quotes it.

Do not build the tickets. No tests to run, no full suite (Chieu: E5 (b)), no version bump.

## Working rule (SQ-27)
- Read the task and the three source files before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send `STATUS 05: still reading <what>, <n> more turns` to the Team Lead.
