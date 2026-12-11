# 21 An account switch moves a team together

Status: ready-for-agent
Blocked by: 20
Aim: Move a whole team between accounts
Estimate: 3h
Depends on: 20

## Problem
`cautoswitch` moves agents one at a time, so a busy agent stays on the old account and cannot reach the ones that moved (each account has its own session list).

```diagram one move, per herdr workspace
workspace default changes
  ▼
ask: save notes, hold (switch.hold)
  ▼
wait: every member ready
  ▼
go 1: members that were idle
  ▼
go 2: members that were working
  ▼
all moved, switch.hold removed
```

## Change
Applies when not Windows and `CSWITCH_RESPAWN` is not `off`; else behaviour of today.

- **Members:** every squad pane of the workspace that is off the workspace default. A member that appears later joins; a closed pane leaves.
- **Hold ask** (`herdr agent prompt`, once per member, starts `ACCOUNT SWITCH: `). It names the members the team waits for (working or blocked) and says: start nothing new; write `<home>/roles/<name>.notes.md`; end the turn and wait for the go; answer only what a still-working teammate needs, note the rest.
  - idle or done, no background work: "save notes now, then hold";
  - working or background work: "the team is waiting for you: finish the current step, then save notes and hold";
  - blocked or state unknown: no prompt (it could answer a dialog); ask when it clears.
- **Blocked member:** one `herdr notification show` per member per move, and a log line. The team keeps waiting, with no time limit.
- **Ready:** asked, idle or done, no background work, notes newer than the ask. A working member is waited for with no time limit.
- **Idle without notes** for `CSWITCH_NOTES_WAIT` (counted from the first tick seen idle after the ask): ready, marked for resume.
- **Hold file:** each tick, in each home with a member: `switch.hold` = `{"until": now + 900, "names": [members not yet given the go]}`. The names of all workspaces' moves in that home are merged.
- **Go**, when every member is ready: wave 1 = members that were not working at the ask, wave 2 = the rest. Take a wave out of `names`, then send each its go. Wave 2 starts when every wave 1 member is seen on a new pane or has fallen back.
  - go prompt (starts `ACCOUNT SWITCH: go`): update the notes if anything changed, then run `squad-respawn <name>` if the first message found you mid-task, `squad-respawn <name> --lazy` if you were idle or waiting (the agent picks, ADR 0042);
  - Process Coach, a pane with no roster row, a member marked for resume: `cswitch` resume (today's path, `MAX_INFLIGHT` unchanged);
  - a member not moved `CSWITCH_NOTES_WAIT` after its go and not working: `cswitch` resume.
- **Old account at its limit** (a member's account is full): no hold; remove `switch.hold`, resume every member as today.
- **End:** every member moved or resumed: remove `switch.hold` (or the move's names from it).
- **Release:** an asked member that is resumed with `cswitch` (also after its go), or is on the default again without having respawned, gets one prompt starting `ACCOUNT SWITCH: go`: carry on with what you held, no respawn. Send it when the workspace has no open move and the member is on the workspace default; never while it is blocked or unknown (try again later).
- No wake step for the workspace while a move is open; `pause()` is at most 60 s then.

## AC
- AC1: two off-default roster members, one idle, one working: one hold prompt each, with the two texts above, both naming the working one; `switch.hold` lists both; no `squad-respawn` asked.
- AC2: the idle one saved notes, the other still works: no go, no `cswitch`.
- AC3: both ready: go to the idle one only; the other gets its go after the first is on a new pane; after both moved, no `switch.hold`.
- AC4: a blocked member: no prompt to it, one notification, still waiting after `CSWITCH_NOTES_WAIT`; unblocked, it is asked.
- AC5: a member's account is full: no `switch.hold` left, members resumed with `cswitch`.
- AC6: a Process Coach member gets the hold ask and is resumed with `cswitch` at go; its prompt never says `squad-respawn`.
- AC7: a member idle without notes past the wait is resumed at go.
- AC8: `CSWITCH_RESPAWN=off`: no hold prompt, no `switch.hold`.
- AC9: a later tick of an open move writes a larger `until`.
- AC10: an asked member resumed with `cswitch`, or dropped because the default flipped back, gets exactly one release prompt, after the move is closed and while it is on the default; it never says `squad-respawn`; a member never asked gets none.

## Behaviour
- B1: drive one move with the stubs in `tests/ca_stubs.py` (temp `HOME`, stub `herdr`): quote the prompts in order, the `switch.hold` content between ticks and the `cswitch.log` lines. Never run the real `cautoswitch` or restart the running one.

Files: `tools/claude-accounts/bin/cautoswitch`, `tools/claude-accounts/HANDOFF.md`, `tests/test_ca_autoswitch.py`.

## Technical notes
- State is in memory. After a restart of `cautoswitch` the move starts again (a second hold ask is harmless); a dead one leaves a hold that expires in 900 s.
- Existing tests that expect the immediate respawn ask are changed to the two steps. None is removed or skipped.
- Update the module docstring and `HANDOFF.md`.
- `.scratch/autoswitch-respawn/issues/06-notes-path-gaps.md` stays out. Do not change its rows 1 and 3; say in `## Review` whether row 2 is still reachable.
- Plain `docs/adr` text is written at promotion (23), not here.

## Comments
