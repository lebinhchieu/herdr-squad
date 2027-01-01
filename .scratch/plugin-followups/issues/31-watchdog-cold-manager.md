# 31 The watchdog restarts a Manager whose session moved

Status: done (0.14.1)
Blocked by: none
Seen in: a product goal outside this repo, its goal Manager, 2026-12-30 to 2027-01-01: the prompt cache was lost over long idle gaps and no `cold-cache:` line ever named the Manager.

## Causes
1. Only `squad-spawn` writes the roster's Session. After `claude --resume`, `/clear` or `herdr agent rename` the cold pass read a dead session, found no turn and skipped without a log line.
2. `herdr-bg` knew one end marker, `[exited with code`. A killed shell ends with `[killed]`, so it stayed "running" and the cold pass skipped the agent.
3. Nothing looked at the old pane between the start of a watchdog respawn and `herdr pane close`.
4. `/inbox` read only `SQUAD_ROLE` and the home variables, which a hand-typed `claude --resume` does not set.

## AC
1. Roster says A, herdr says B for a live rostered name: after one pass the roster says B, one log line names both, the cold pass measures B.
2. `squad-respawn` looks for a running subagent in the live session.
3. A shell whose output ends `[killed]` is dropped at the next hook event and the token clears.
4. A prompt that reaches the old session during a watchdog respawn leaves the old pane, name and roster unchanged, with one log line.
5. A Manager resumed by hand, whose session id is in the roster, has `/inbox` and the same guards as a spawned one.

## Comments
- The four hooks named in the report (manager guard, merge gate, path guard, away hook) already had the roster fallback (since 0.12.6 or earlier). They were off because of cause 1; only `/inbox` lacked it. A test now holds the merge gate, the path guard and the away switch to it.
- End markers: 466 ended task outputs on the reporting machine hold only `[exited with code N]` (392) and `[killed]` (74).
- Not in the report: a nested `claude -p` inherits `HERDR_PANE_ID`, so its session is never written to the roster.
- Open: the cold pass skips a background shell with no time limit, while the idle pass stops after `SQUAD_WATCHDOG_BG_MAX`.
- Open: `squad-inbox add` still needs `SQUAD_ROLE` and the home variables in a session resumed by hand.
