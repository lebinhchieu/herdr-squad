# 30 A failed send goes through herdr

Status: done (0.13.5)
Blocked by: none
Aim: Agents on two accounts can still message each other
Seen in: a product scope outside this repo, 2026-12-17: two busy agents stayed on the old account during a switch and sends to and from the team failed. Asked by Chieu.

## AC
1. A send that fails to a live agent of the squad is typed into its pane through herdr, and the first line names the sender and says it is not the user.
2. It is logged and moves the task state like a sent message, and the sender is told not to resend it.
3. The recipient is blocked, still starting or has no pane: nothing is logged and the sender is told.
4. After the switch no agent is woken to resend a message that herdr delivered.

Decision: `docs/adr/0053-failed-sends-go-through-herdr.md`.
