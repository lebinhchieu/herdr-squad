# 28 Auto-switch is off while a pair is open

Status: done (0.13.3)
Blocked by: none
Aim: Auto-switch asks to leave pair mode first
Seen in: a product goal outside this repo, 2026-12-28: two Managers running pairs had no quiet minute for 66 and 123 minutes, so `cautoswitch` could not have moved them. Decided by Chieu.

## AC
1. A workspace whose Manager has a pair scope with an unfinished task: the default account stays and no pane is moved.
2. At the threshold Chieu gets one notification that asks to turn the pair into a team.
3. The pair finished, closed or turned into a team: auto-switch works again at the next pass, with no restart.
4. A workspace with no pair works as before.

## Known limits
- A goal Manager does not get SIZE-25 to SIZE-27 (lone scopes only), so it has no written steps for leaving a pair.
- Not fixed here: `cwake` waits only for `idle`, so a wake-up is dropped when herdr says `done` (10 of 17 dropped wake-ups in the log).
