# Evidence: 21 21 An account switch moves a team together

## Behaviour

All checks use the stubs of `tests/ca_stubs.py` (temp `HOME`, stub `herdr`, `claude`, `pgrep`, `cswitch`). No real `cautoswitch`, `cswitch`, `squad-respawn` or herdr prompt ran.

Code sha `af1426ab`; it holds the merge of 20's passed sha (`53ce1c57`). `test_ca_autoswitch` and B1 were run again on `af1426ab`, the other files on `53ce1c57` (only `cautoswitch`, its test and HANDOFF changed since). `git merge-base --is-ancestor 6f46ded1 HEAD` exits 0.

| Run (`PYTHONDONTWRITEBYTECODE=1`, one file at a time) | Result |
|---|---|
| test_ca_autoswitch | 69 tests, OK |
| test_ca_install | 22 tests, OK |
| test_ca_launchers | 86 tests, OK (3 skipped, file not edited) |
| test_squad_spawn (reads `switch.hold`) | 142 tests, OK |
| test_squad_watchdog (reads `switch.hold`; `-m unittest discover`) | 136 tests, OK |
| test_windows_safe (SQ-10) | 14 tests, OK |
| test_utf8_helpers (SQ-10) | 14 tests, OK |
| test_instructions (SQ-10) | 16 tests, OK |

Per AC: see `## Checks`.

### B1: one move, driven tick by tick

`until` is shown relative to the time it was read; `<home>` is the temp scope. dev-a was idle, dev-b working, coach a Process Coach. Re-driven on `af1426ab`; the two `squadhold.py` lines run 20's reader on the hold written at tick 3.

```text
# tick 1: default c3, three panes on c2
switch.hold: {"until": now+900, "names": ["coach", "dev-a", "dev-b"]}
prompt p1: ACCOUNT SWITCH: this workspace moves from account c2 to c3, the whole team together. If you already run on c3 (`CLAUDE_CONFIG_DIR` unset = c1, `~/.claude-N` = cN), ignore this. The team waits for: dev-b. Start nothing new; save notes now, then hold. Once no background shell, monitor or subagent of yours is running, write <home>/roles/dev-a.notes.md (NOTE-1), including any message you still owe or failed to send. Then end the turn and wait for the go (a message that starts `ACCOUNT SWITCH: go`). Until then answer only what a still-working teammate needs and note the rest.
prompt p2: ACCOUNT SWITCH: this workspace moves from account c2 to c3, the whole team together. If you already run on c3 (`CLAUDE_CONFIG_DIR` unset = c1, `~/.claude-N` = cN), ignore this. The team waits for: dev-b. Start nothing new; the team is waiting for you: finish the current step, then save notes and hold. Once no background shell, monitor or subagent of yours is running, write <home>/roles/dev-b.notes.md (NOTE-1), including any message you still owe or failed to send. Then end the turn and wait for the go (a message that starts `ACCOUNT SWITCH: go`). Until then answer only what a still-working teammate needs and note the rest.
prompt p3: ACCOUNT SWITCH: this workspace moves from account c2 to c3, the whole team together. If you already run on c3 (`CLAUDE_CONFIG_DIR` unset = c1, `~/.claude-N` = cN), ignore this. The team waits for: dev-b. Start nothing new; save notes now, then hold. Once no background shell, monitor or subagent of yours is running, write <home>/roles/coach.notes.md (NOTE-1), including any message you still owe or failed to send. Then end the turn and wait for the go (a message that starts `ACCOUNT SWITCH: go`). Until then answer only what a still-working teammate needs and note the rest.
# tick 2: dev-a and coach saved notes, dev-b works
switch.hold: {"until": now+900, "names": ["coach", "dev-a", "dev-b"]}
# tick 3: dev-b saved notes, idle: go wave 1
switch.hold: {"until": now+900, "names": ["dev-b"]}
# SQUAD_RESPAWN=1 python3 bin/squadhold.py dev-a <home>  -> exit 0
# SQUAD_RESPAWN=1 python3 bin/squadhold.py dev-b <home>  -> exit 2
prompt p1: ACCOUNT SWITCH: go. The team is ready for account c3. Update <home>/roles/dev-a.notes.md if anything changed, then run `squad-respawn dev-a` if the first ACCOUNT SWITCH message found you mid-task, or `squad-respawn dev-a --lazy` if you were idle or waiting for someone. Give the Bash call a 10 minute timeout.
# tick 4: dev-a on a new pane: go wave 2
switch.hold: {"until": now+900, "names": []}
prompt p2: ACCOUNT SWITCH: go. The team is ready for account c3. Update <home>/roles/dev-b.notes.md if anything changed, then run `squad-respawn dev-b` if the first ACCOUNT SWITCH message found you mid-task, or `squad-respawn dev-b --lazy` if you were idle or waiting for someone. Give the Bash call a 10 minute timeout.
# tick 5: dev-b on a new pane
switch.hold: no file
prompt p3: ACCOUNT SWITCH: go. You are on account c3: carry on with what you held, including any message you noted. No respawn.
# cswitch.calls: ["3 p3"]
# cswitch.log
autoswitch: asked: dev-a(p1) on c2 to save notes and hold for c3
autoswitch: asked: dev-b(p2) on c2 to save notes and hold for c3
autoswitch: asked: coach(p3) on c2 to save notes and hold for c3
autoswitch: go: resuming coach(p3)
autoswitch: go: dev-a(p1) to respawn on c3
autoswitch: retry: cswitch coach(p3) c2 -> c3
p3 stub -> account 3: stub
wake: p3 coach messages.jsonl unreadable ([Errno 2] No such file or directory: '<home>/messages.jsonl'); not pending
p3 stub done
autoswitch: respawned: dev-a now on pane p9 (c3)
autoswitch: go: dev-b(p2) to respawn on c3
autoswitch: respawned: dev-b now on pane p8 (c3)
autoswitch: released: coach(p3) carries on on c3 without a respawn
```

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | tests/test_ca_autoswitch.py::WakeTest::test_team_holds_until_all_are_ready_then_goes_in_two_waves: tick 1, one hold ask each, both name dev-b; `switch.hold` lists both; no `squad-respawn` | - | - |
| AC2 | tests/test_ca_autoswitch.py::WakeTest::test_team_holds_until_all_are_ready_then_goes_in_two_waves: tick 2, no new prompt, `cswitch.calls` empty | - | - |
| AC3 | tests/test_ca_autoswitch.py::WakeTest::test_team_holds_until_all_are_ready_then_goes_in_two_waves: go to dev-a only, dev-b's go after dev-a is on p9, then no `switch.hold` | - | - |
| AC4 | tests/test_ca_autoswitch.py::WakeTest::test_a_blocked_member_is_waited_for_and_asked_when_it_clears | - | - |
| AC5 | tests/test_ca_autoswitch.py::WakeTest::test_a_full_account_is_resumed_at_once_with_no_hold | - | - |
| AC6 | tests/test_ca_autoswitch.py::WakeTest::test_coach_and_an_agent_without_notes_are_resumed_at_the_go | - | - |
| AC7 | tests/test_ca_autoswitch.py::WakeTest::test_coach_and_an_agent_without_notes_are_resumed_at_the_go (idle without notes aged past the wait) | - | - |
| AC8 | tests/test_ca_autoswitch.py::WakeTest::test_unasked_agents_are_resumed_and_a_dry_run_asks_nobody (`off`: no prompt, no `switch.hold`) | - | - |
| AC9 | tests/test_ca_autoswitch.py::WakeTest::test_team_holds_until_all_are_ready_then_goes_in_two_waves: `until` of tick 2 is larger than tick 1's | - | - |
| AC10 | tests/test_ca_autoswitch.py::WakeTest::test_coach_and_an_agent_without_notes_are_resumed_at_the_go (resumed with `cswitch`: one release each, no `squad-respawn`) and ::test_a_member_dropped_by_a_flip_back_is_released_once_and_never_into_a_dialog (flip back; none to a member never asked) | - | - |

## Review

Fresh-context review subagent (sonnet, effort high) over `6858a2f1..b2fdeac3`; the 66 tests then passed. Findings, all fixed in `c7eea25b`:

| # | Finding | Fix |
|---|---|---|
| 1 | A member told to "wait for the go" could never get one (resumed with `cswitch`, or the default flipped back) | Release prompt (Tech Lead ruling, ticket **Release** bullet and AC10) |
| 2 | A default change after a go forgot the member; it went back into `switch.hold` names and its `squad-respawn` was refused | A go'd member is kept and settled; `to` records the go's account for the loop guard |
| 3 | `switch.hold` was removed before the `cswitch` resumes had run | A resumed member keeps the move open until it is on the default, at most `CSWITCH_NOTES_WAIT` |
| 4 | `--once` sent hold asks and exited, so no go ever came | `--once` starts no team move (logs `not moved`); bounded, no loop. HANDOFF probe updated |

A second fresh-context review (sonnet, effort high) over `b2fdeac3..32237724`, `tools/claude-accounts` and the test file only, for the code written after the first:

| # | Finding | Outcome |
|---|---|---|
| 1 | The hold for a resumed member ends after `CSWITCH_NOTES_WAIT` even if its `cswitch` keeps skipping; the others are then released while it is still off the default | Kept on purpose: a stuck pane must not hold the team (and every spawn of its home) for ever. Stated in HANDOFF |
| 2 | `--once` could still ask one pane when another, on a full account, had a `cswitch` pending | Fixed in `af1426ab` |
| 3 | A member that landed on a newer default was recorded as asked for the old go's account | Fixed in `af1426ab` |
| - | Default flips back after a go: the release can follow the respawn go | Not harmful: either way it ends on the default |

The fixes of 2 and 3 are one line each and have no test of their own.

- A pane with `SQUAD_NAME` but no home is not a member (Tech Lead ruling): it is resumed as before.
- `autoswitch-respawn` 06 row 2 (open asks hold both `MAX_INFLIGHT` slots, so a full account's resume waits): not reachable, hold asks and respawns take no slot. Rows 1 and 3 untouched.
- Wave 2 does not wait for a resumed member to arrive, and the wake step is held only by `MOVES` and pending `cswitch`, as before.
- A resumed pane with cut-off work can get both the wake prompt and the release.
- State is in memory: a restart of `cautoswitch` forgets who is owed a release. A held member still off the default is asked again; one already on the default is not released.
- Changed tests: `test_busy_pane_is_not_asked_and_at_most_two_move_at_once` is now `test_a_blocked_member_is_waited_for_and_asked_when_it_clears`; the full-account test is `..._with_no_hold` (a working pane gets `cswitch` too; the real `cswitch` skips a busy one). The coach test ages `idle_at` instead of setting `CSWITCH_NOTES_WAIT=0`. Wake tests set `CSWITCH_RESPAWN=off`. None newly skipped.
