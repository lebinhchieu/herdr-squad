# 18 The watchdog restarts an agent that is busy again

Status: ready-for-agent
Blocked by: none
Aim: Stop the watchdog from acting on an old notes request
Estimate: 1h
Depends on: none

Source: scope autoswitch-respawn, 2026-12-11, seen live on its Manager and Team Lead; scope team-switch (Conflicts: the same session taking new work).

## Problem
A cold-cache prompt stays pending in `watchdog.cold.json` after the session it was sent to is gone, or after that session took new work. A later write of the notes file is then read as the answer, and the watchdog restarts an agent that is working.

```diagram seen on 2026-12-11 (+07)
07:30 prompt sent, agent idle 407 min
  ▼
by 08:09 all agents gone, watchdog stops
  ▼
08:29 new Manager session starts
  ▼
08:33 notes saved, watchdog starts again
  ▼
08:34 restarted 1 min after work [fail]
```

## Cause
`bin/squad-watchdog`, `cold_cache_pass`. While a prompt is pending the pass sets `turn = None` and skips the idle and context checks. It then compares only the notes' mtime with `prompt_ts`, and the entry does not record which session was prompted.

## Change
- Store the roster's session id in the entry (key `session`) when a prompt is sent.
- Each pass, before the notes check and before a second prompt, a pending entry is stale when:
  1. its `session` differs from the roster's session for that name, or it has no `session` key; or
  2. that session's transcript holds new work after `prompt_ts`.
- New work = a main-thread record (not `isSidechain`) newer than `prompt_ts` that is either a `type: "user"` record with an `origin.kind`, or a `type: "attachment"` record with `attachment.type: "queued_command"` and an `attachment.origin.kind`; and whose text does not start with `COLD CACHE: `. The text is the string content, `attachment.prompt`, or the joined `text` blocks.
- The real cold prompt (82 transcripts checked 2026-12-11): `type: "user"`, `message.content` a string that starts exactly `COLD CACHE: `, `origin.kind` `human`, no `isMeta`. AC2's fixture writes that shape; no stripping is needed.
- A tool result, a `system-reminder` record and a skill body carry no `origin`, so the notes turn itself never counts.
- A stale entry is reset (no `prompt_ts`, no `session`), one log line `cold-cache: stale prompt dropped <name> (new session)` or `(new work)`, and the pass goes on as for any agent with no pending prompt.
- Keep the check in `bin/squad-watchdog` (use `squadtranscript.find_transcript`, `read_lines`, `parse_ts`). Ticket 19 edits `bin/squadtranscript.py` at the same time.
- Read the transcript only for a pending entry.

## AC
- AC1: a prompt is pending for session A; the roster now names session B, with fresh notes and a turn under 55 min old: no respawn, and the entry holds no `prompt_ts`.
- AC2: a prompt is pending for session A; A writes its notes, and its transcript after `prompt_ts` holds the `COLD CACHE: ` prompt (origin `human`), an assistant turn and a `tool_result` record: still one `--lazy` respawn.
- AC3: a pending `watchdog.cold.json` entry with no `session` key and fresh notes raises no error and causes no respawn.
- AC4: a prompt is pending for session A; A gets a user record with an `origin.kind` and other text, then writes notes: no respawn, the entry holds no `prompt_ts`.
- AC5: the same as AC4 with the new work as a `queued_command` attachment.

## Behaviour (in `## Behaviour` of evidence.md)
- B1: replay the diagram with `squad-watchdog tick --home <temp home> --herdr-json <file> --now <time>` against a temp `CLAUDE_CONFIG_DIR`: quote the `watchdog.log` lines, with `stale prompt dropped` and without `respawned lazy`. Run it with a `PATH` stub for `herdr`, so no real pane is prompted.

Extend `ColdCacheTest` in `tests/test_squad_watchdog.py` (add a user-record helper next to `turn()`); no new file.
Files: `bin/squad-watchdog`, `tests/test_squad_watchdog.py`.
SQ-10: the diff edits `bin/`, so also run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` and quote the result.

## Technical notes
- No stored-data break: an old pending entry is dropped once; at worst the agent is prompted again.
- Safe direction: any doubt cancels. A nudge or wake sent to a Manager or Team Lead is new work; the next spell prompts again after 55 min idle.
- Not covered: a session that writes notes on its own with no new prompt after `prompt_ts` still counts as the answer.

## Comments
