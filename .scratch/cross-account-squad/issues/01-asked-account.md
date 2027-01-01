# 01 An agent on an asked account

Status: ready-for-human
Blocked by: none
Aim: Chieu names an account for a task, the squad uses it
Seen in: a product scope outside this repo, 2026-12-17 (ADR 0053): its one account was full, so the whole team had to move. Asked by Chieu, 2027-01-01.

## AC
1. Without a request nothing changes: no account check, no extra variable, the workspace's account.
2. `Account: N` in a ticket, or `--account N`, starts that agent on account N; a respawn keeps it and `cautoswitch` leaves it there.
3. An account that cannot work refuses the spawn before anything is made, with the reason.
4. An agent whose asked account stops working later: the Manager is told once, with the reason.
5. Agents on two accounts message each other both ways; a message to a starting or blocked pane arrives later.
6. The Manager's rules say to tell Chieu with choices, and never to pick an account itself.

Decision: `docs/adr/0055-an-agent-on-an-asked-account.md`. The options first offered are in `../round1.md`; Chieu chose per-task requests instead.
