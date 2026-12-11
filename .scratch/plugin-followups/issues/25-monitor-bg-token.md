# 25 A running Monitor shows on the herdr pane

Status: ready-for-agent
Blocked by: none
Aim: Show a waiting Monitor as background work
Estimate: 1h 30m
Depends on: none

Source: scope team-switch, Manager's ASK 25, 2026-12-11. Reproduced by the Manager with a temp `HERDR_BG_STATE_DIR` and `HERDR_BG_TASKS_GLOB`. Not scheduled: Chieu decides at check-in.

## Problem
`hooks/herdr-bg` writes a Monitor row, then `reconcile()` drops every row with no `<tasks dir>/<id>.output`; a Monitor has no such file, so herdr never shows a bg token for an agent waiting on one. The watchdog, the sleep notes (22) and the team move (21) then see that agent as plain idle.

```text
Monitor hook, today          Monitor hook, after
write row  b2 monitor        write row  b2 monitor  <expiry>
reconcile: no b2.output      reconcile: monitor row, no file check
  -> row dropped               -> kept until <expiry> or TaskStop
token: none                  token: "⏵ 1 monitor"
```

## Change
- In `hook()`, a `Monitor` row gets a 5th column, `expiry` (epoch s) = start + `tool_input.timeout_ms`. `timeout_ms` can be a number or a string (`"300000"` in real transcripts): read it with `tonumber`. Missing or not a number: 300000 (5 min, what the real tool result says it expires at).
- `persistent` (a boolean or the string `"true"`): expiry = start + `TTL_MS` (1 h, the token's own limit).
- In `reconcile()`, a `monitor` row is kept while `now < expiry` and is not checked against an `.output` file. A `shell` row is checked as today. A `monitor` row with no 5th column (written by the old hook) is dropped, as today.
- `TaskStop` already removes a row by id: unchanged.
- `list` shows a monitor row as before; update the header comment of the script ("Liveness comes from ...").
- Known limit, stated in the header: a Monitor whose source ends before its expiry keeps the token until the expiry (at most 5 min with the default, 1 h persistent); no hook event tells the end. The watchdog's `SQUAD_WATCHDOG_BG_MAX` still caps what counts as work.
- Optional, only if it costs 10 lines: the `Stop` event input has `transcript_path`; a `<task-notification>` with the id and a finished status could end a row early. Not an AC; say in `## Review` what you found.

## AC
- AC1: a `Monitor` hook payload (`tool_response.taskId`, `timeout_ms: 300000`) with no `.output` file leaves one row, and the herdr stub is called with `--token bg=⏵ 1 monitor `.
- AC2: `timeout_ms` as the string `"300000"` gives the same row and the same expiry as the number.
- AC3: with the row's expiry in the past (a hook event after it), the row is gone and the call is `--clear-token bg`.
- AC4: `persistent` as `true` and as `"true"`: the row is kept, expiry about start + 3600 s.
- AC5: a `TaskStop` with that id removes the row and clears the token.
- AC6: a Bash shell and a Monitor of one session: `--token bg=⏵ 1 shell · 1 monitor `; the shell is still dropped once its `.output` has `[exited with code`.
- AC7: a `monitor` row of 4 columns (old format) in the state file is dropped, and no hook call fails on it.

## Behaviour
- B1: run the hook with a stub `herdr` on a temp `HERDR_BG_STATE_DIR` for a Monitor payload: quote the state file and the stub's calls.

Files: `hooks/herdr-bg`, `tests/test_herdr_bg.py` (extend it; no new file).
Also run `tests/test_hooks_json.py`, `tests/test_squad_spawn.py` (names herdr-bg) and the grep hits of `hooks/herdr-bg` over `tests/`. ADR 0029 (watchdog counts a bg shell as work) is unchanged; say so in `## Review`.

## Technical notes
- Touched files: `hooks/herdr-bg` and its test only. No other ticket of this scope touches them.
- Compatible both ways: an old state file is read by the new hook (AC7); the new 5th column is ignored by `list`'s awk (it prints columns 1 to 4).
- GNU `sed -i` and the no-lock limits of the header stay as they are.

## Comments
