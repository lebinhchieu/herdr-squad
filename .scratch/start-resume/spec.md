# start-resume

Chieu's items 1, 2 and 4 of goal squads-ux (`$GOAL_DIR/goal.md`). Decisions: `$GOAL_DIR/shared/decisions.md` (resume watchdog, pick lists).

1. A manual resume starts the Manager's watchdog if none is running; an automatic respawn does not.
2. `squad-start --resume NAME --lazy`, and a `Resume lazy` command in /squads.
3. `squad-start` without `--squad`, and `--resume` without a name, print a numbered list in the terminal and read the pick: squad first, then goal or lone scope. Fast.
