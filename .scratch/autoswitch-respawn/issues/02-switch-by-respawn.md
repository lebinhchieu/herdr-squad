# 02 Account switch moves squad agents by notes and respawn

Status: ready-for-agent
Blocked by: none
Aim: Account switch moves squad agents by notes and respawn
Estimate: 2h 15m
Depends on: none (01 proposed for drop)

Squad panes (`SQUAD_NAME` set): write notes, then `squad-respawn` (working) or `squad-respawn --lazy` (idle or waiting) on the new account.
Panes without `SQUAD_NAME` keep `cswitch` resume.

Design: `design.md` sections 3, 4, 6. Only cautoswitch changes; manual `cswitch` stays a resume.
Files: `tools/claude-accounts/bin/cautoswitch`, `tests/test_ca_autoswitch.py`, `tools/claude-accounts/HANDOFF.md`, `tools/claude-accounts/README.md`, `tools/claude-accounts/skill/SKILL.md`
Not touched: `cswitch`, `cwake`, `bin/`.
Harness: `tests/test_ca_autoswitch.py` + `tests/ca_stubs.py` (stub herdr logs `agent prompt`; a respawn is shown by killing the old stub claude and spawning one of the same name on a new pane; a `roster.md` in the scope dir turns the path on; `fake_clock` for the timeout).

## Technical AC
- T1 Notes path only when the conditions of design section 4 "Who gets it" hold; otherwise (a `token-coach` pane included) `cswitch` resume as today. The existing tests pass unchanged. Windows and `CSWITCH_RESPAWN=off` resume.
- T2 The ask is one `herdr agent prompt` with the section 4 text: both account numbers, the notes path, both `squad-respawn` forms, the ignore-if-already-switched line, the background-work condition, the 10 minute timeout.
- T3 A `blocked` pane or one with `tokens.bg` is not prompted and backs off. A pane whose account has 5h or 7d >= 100 is resumed at once, also when that happens during an open ask and the agent is not `working`.
- T4 The state table of section 4 holds: done on a new pane on target; wait before the timeout; keep waiting while `working`; resume after the timeout otherwise; never ask a name twice for the same stay off default; loop guard resumes and logs a hint to check the `cdefault` line in the shell rc. The old pane of a respawned name is never `cswitch`ed.
- T5 At most `MAX_INFLIGHT` moves at once, asks and resumes counted together.
- T6 Wake: none while an ask of the workspace is open; no prompt to a respawned pane; a resumed or unasked sender with a failed `SendMessage` since the first ask is still woken.
- T7 New log lines go through `log()` and contain no ` -> account `, ` done`, ` skipped:` that a parser would take for a pane line. `--dry-run` logs the would-be ask and prompts nothing.
- T8 While an ask is open the loop sleeps `min(interval, 60)` s.
- T9 `HANDOFF.md`, `README.md`, `SKILL.md` describe the notes path, the required shell rc line (`CLAUDE_CONFIG_DIR` from `cdefault`, as in design section 1), `CSWITCH_RESPAWN`, `CSWITCH_NOTES_WAIT`, the restart after merge, and name the live ask + self-respawn as unverified until a real switch.
- T10 Tests (with `PYTHONDONTWRITEBYTECODE=1`, as `run_suite.py` does): `test_ca_autoswitch.py`, `test_ca_launchers.py`, `test_ca_install.py` and any other `grep -rl` hit for what changed; quoted in `## Behaviour`.
- Also commit the tickets to `.scratch/autoswitch-respawn/issues/` (first Developer task).

## Working rule (SQ-27)
- Read the ticket and its `Files:` (at most 4 more) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send `STATUS 02: still reading <what>, <n> more turns` to the Team Lead.
