# 0053: A failed SendMessage goes through herdr

Status: accepted (Chieu, 2026-12-31). Relates to 0042 and 0043 (account switch); neither text changes.

Seen in: a product scope outside this repo, 2026-12-17. Its account was full, so the team was resumed one by one. Two busy agents stayed on the old account for about 8 minutes and sends between them and the team failed with `No agent named ... is reachable`.

## Context
- SendMessage reaches only sessions of the sender's own account. Herdr reaches every pane.
- Text typed by herdr arrives as user input: without a mark, a teammate's message reads like Chieu's own words.

## Decision
- The PostToolUse hook `squad-log-message` delivers a failed send with `herdr agent prompt` (`bin/squadrelay.py`). The agent does nothing.
- The first line names the sender and says it is not the user and approves nothing.
- Only to a live name on a roster of the same squad, and not to a pane that is still starting or blocked on a dialog. Then the sender is told it was not delivered.
- A relayed message is logged (`via: herdr`) and feeds the task state like any other. `cwake` does not count it as failed.

## Alternatives rejected
A rule that tells agents to run `herdr agent prompt`: it skips the hand-in gate, the message log and the task state, needs a permission per role, and drops the sender's name. One session list across accounts: rejected on 2026-12-11.

## Known limits
- The squad report counts a relayed message as human input, as it does for watchdog prompts.
- It lands in the prompt box, also when Chieu is typing there.
- "Delivered" means that herdr accepted the text, not that the agent read it.
