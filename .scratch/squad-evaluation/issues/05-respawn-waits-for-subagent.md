# 05 Respawn waits while a subagent runs

Status: done
Blocked by: none
Aim: no respawn kills a subagent that is still working
Estimate: 3h
Depends on: none

## Why
Seen by Chieu (TODO.md before 2026-12-21): a Developer ran `/implement`, spawned a code-review subagent, went idle while it waited, passed its context line, and was respawned. The respawn closed the pane and killed the subagent.

Nothing guards this. `bin/squad-respawn` has no subagent check. `bin/squad-watchdog` reads `isSidechain` only to skip those lines (:805, :876). A subagent that runs for a while also leaves the main thread idle, so the cold-cache pass (55 min idle) can pick it too.

## Technical AC
- T1 A helper in `bin/squadtranscript.py`, `subagent_running(session) -> name or None`, finds a subagent still running. Check both signs on a real transcript first, and use what holds:
  - an Agent tool_use in the main thread with no matching tool_result or completion notice;
  - a file under the session's `subagents/` written in the last 10 minutes.
  The ticket's `## Comments` records which sign was used and the transcript it was checked on.
- T2 `squad-respawn <name>` without `--force` refuses while T1 finds a subagent. It exits 1 and says `<name> has a subagent running (<id>); wait for it, or use --force`. `--lazy` refuses too.
- T3 The watchdog's cold-cache pass and the sleep notes phase skip such an agent, with one log line each: `cold-cache: <name> skipped: subagent running`.
- T4 A rule line in `templates/squad/process/cost.md`, next to the 600k line: "Never respawn yourself while a subagent you started is running; write your notes, wait for its result, then respawn."
- T5 Tests: one refuse case in `tests/test_squad_respawn.py` and one skip case in `tests/test_squad_watchdog.py`, both with a fixture transcript. Run them, plus the `grep -rl` hits for `cost.md`'s changed line.

Files: `bin/squadtranscript.py`, `bin/squad-respawn`, `bin/squad-watchdog`, `templates/squad/process/cost.md`, tests above.

## Comments
- 2026-12-21: built on branch `squad-eval-fixes` (uncommitted). T1 sign used: both. A foreground Agent/Task tool_use with no tool_result, or a tool_result whose `toolUseResult.status` is `async_launched` (its `agentId`) with no later `<task-id>` in a `<task-notification>`. A subagent counts only while `subagents/agent-<id>.jsonl` (else its start) is under 30 min old. Checked on a real transcript of this repo's project dir: whole file gives none; cut before the first notice gives the first audit agent; 2h later gives none. T3 log text is `cold-cache: skipped: subagent running <name> (<id>)`, matching the other skip lines. T4 dropped: the line pushed the Developer's composed rules past the 7100 B cap (test_dev_rules_size), and the refusal message carries the instruction, as with EVID-0 (ADR 0034). Tests: test_squad_respawn (36), test_squad_watchdog (154), and 14 more files that use the transcript reader: OK.
