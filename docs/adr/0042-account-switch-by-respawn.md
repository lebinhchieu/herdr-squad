# 0042: An account switch moves squad agents by respawn, not by resume

Status: accepted. Relates to 0033 (the watchdog respawns roles) and 0012 (the account launchers live in this repo); neither text changes.

## Context
A resume on another account has no usable prompt cache: the new session pays to rewrite its whole context.

## Decision
- **Switch by respawn.** `cautoswitch` prompts a squad agent that is off its **Workspace default** to write its notes and then run `squad-respawn` itself. The agent picks the form: plain when it was mid-task, `--lazy` when it was idle or waiting.
- **Who is asked:** not on Windows, `CSWITCH_RESPAWN` not `off`, the agent's **Home** has a roster row for it, and it is not a **Process Coach** (which may not run `squad-respawn`). A pane that is blocked, has background work or has no known state is not asked, and neither is a prompt that fails to send: it is retried later.
- **Verified:** `cautoswitch` looks for a new pane of the same name.
- **Fallback, a `cswitch` resume:** for an agent that does not qualify to be asked; for one whose account is at 100% (once asked, only when it is not working); for one that has not respawned in time and is not working; and for a respawned one that is off the same **Workspace default** again within an hour.
- **Account of the new pane:** the shell rc line that sets `CLAUDE_CONFIG_DIR` from `cdefault`. That line is a stated requirement.

## 0033 and 0012 stand
- ADR 0033 rejected a role-run respawn as droppable and unverifiable. Here `squad-respawn` refuses without a notes file (an old one only warns), and `cautoswitch` verifies the new pane and has a resume fallback. 0033 stands for the **Cold cache**.
- ADR 0012: the plugin still does not call the launchers.

## Consequences
- `install.sh` never edits `.bashrc`, so the PO keeps the rc line. Without it a respawned pane can start on the wrong account and is then resumed.
- A running `cautoswitch` keeps its old code until restarted. `CSWITCH_RESPAWN=off` restores resume.
- The live ask and the self-respawn are unverified until a real switch.

**Alternatives rejected:** resume only (the cache); `cautoswitch` runs `squad-respawn` itself (it cannot know mid-task from idle, and would use its own herdr workspace); `squad-spawn` forces the account on the new pane (breaks ADR 0012, and only covers a missing rc line).
