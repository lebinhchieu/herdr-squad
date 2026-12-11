# Evidence: 25 A running Monitor shows on the herdr pane

## Behaviour

CLI hook, so no screenshots. Tests: `tests/test_herdr_bg.py` (15: 9 new, `test_f` to `test_n`), stub `herdr` on a temp `HERDR_BG_STATE_DIR` and `HERDR_BG_TASKS_GLOB`.

| AC | Evidence |
|---|---|
| AC1 | `test_f_monitor_without_output_file_is_kept`: no `.output` file, one row of 5 columns, expiry = start + 300 s, last call `--token bg=⏵ 1 monitor --ttl-ms 3600000` (the stub joins the args with one space, so the ticket's trailing space is not visible) |
| AC2 | `test_g_timeout_ms_string_equals_number`: `"60000"` and `60000` (not the default, so the parse is tested) give 5-column rows with expiry start + 60 s; the AC's `300000` is the default and is the case of AC1. `test_h_...`: missing, `"soon"` and `-5` give 300 s |
| AC3 | `test_i_expired_monitor_is_dropped`: expiry set 1 s before start, a `Stop` event: the call is `--clear-token bg`, the state file has no row |
| AC4 | `test_j_persistent_true_and_string_last_an_hour`: `persistent: true` and `"true"` (with `timeout_ms: 1000`): both rows kept, expiry = start + 3600 s |
| AC5 | `test_k_taskstop_removes_a_monitor`: `TaskStop` `m1` clears the token, no row left (live run below) |
| AC6 | `test_l_shell_and_monitor_together`: `--token bg=⏵ 1 shell · 1 monitor `; after `[exited with code 0]` in `b1.output` and a `Stop`: `--token bg=⏵ 1 monitor `, only `m1` left |
| AC7 | `test_m_old_four_column_monitor_row_is_dropped`: rows `m9 monitor 1 watch` and `m8 monitor 1 <empty>` in the state file; the hook exits 0, no row left, `--clear-token bg`. `test_n_...`: an empty label still gives 5 columns |

B1: the hook with a stub `herdr` and a temp state dir, a `Monitor` payload with `timeout_ms: "300000"`, then a `TaskStop` (`cat -A` of the state file, `date +%s` taken just before):

```text
$ date +%s
1796964144
$ cat -A state/s1.tsv          # after the Monitor hook
m1^Imonitor^I1796964144^Iwatch build^I1796964444$
$ cat calls.log
pane report-metadata w1:p1 --source herdr-bg --token bg=⏵ 1 monitor --ttl-ms 3600000
$ cat -A state/s1.tsv          # after TaskStop m1 (empty)
$ tail -1 calls.log
pane report-metadata w1:p1 --source herdr-bg --clear-token bg
```

Ran (stdin closed, `PYTHONDONTWRITEBYTECODE=1`): `test_herdr_bg` (15) and `test_hooks_json` (7): 22 OK; `test_squad_spawn` (142) OK (names herdr-bg); `grep -rl 'herdr-bg' tests/` hits are these three files. `bash -n hooks/herdr-bg` OK. SQ-10 does not apply: the diff edits no `bin/` file and no text a `bin/` tool prints. Changelog: one `added:` line in the v44 entry; no version bump (`plugin.json` stays 0.12.1).

## Review

Fresh-context subagent (sonnet, high) on `HEAD~1..HEAD` of sha b6d45dbe. No finding broke an AC. Findings and fixes:

- Weak tests: `test_f`/`test_g` used 300000, the default, so a broken `tonumber` would pass. Fixed: `test_g` uses 60000 as number and string and asserts start + 60 s. `test_h` and `test_k` could pass with no row: now assert 3 rows and 1 row first.
- bash 3.2 (macOS): `$'\t'` inside double quotes may stay literal. Not verified (only bash 5.2 here), but fixed: `TAB=$'\t'` once, `${rest%%"$TAB"*}` and `${expiry:+$TAB$expiry}`.
- `timeout_ms` above 1 h is capped at `TTL_MS` (the token's own limit; keeps bash arithmetic safe on 1e300). Kept, now named in the header comment. A `timeout_ms` under 1000 gives expiry = start: dropped at once, consistent with the timeout.
- Checked, fine: odd `timeout_ms` inputs (`true`, null, `[1]`, `"nan"`, `"0x10"`, `0.5`, `-5`) fall back to 300 s; a string `tool_input` falls back; empty label keeps 5 columns; old 4-column rows (also with a numeric label) are dropped; shell rows unchanged; no `set -e`, so the `&&` chain is safe; `mktemp` + `mv` leaves no half-written state file; `list`'s awk ignores column 5.

Optional early end by `Stop` transcript: not built. Real transcripts do hold `<task-notification>` blocks with `<task-id>` and `<status>completed</status>` (seen for a Bash task), but I did not find one for a Monitor, whose notifications may come per output line without a finished status; ending a row on a guess could drop a live Monitor. It needs a live Monitor run to settle, so it stays out.

ADR 0029 (watchdog counts a bg shell as work) is unchanged: the hook only keeps a monitor row, and `SQUAD_WATCHDOG_BG_MAX` still caps what counts as work. Re-run after the fixes: `test_herdr_bg` and `test_hooks_json`, 22 OK (`test_squad_spawn` ran before the review fixes and the fixes touch no file it reads: 142 OK).
