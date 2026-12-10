# 0041: An account switch moves squad agents by respawn, not by resume

Status: accepted. Relates to 0033 (the watchdog respawns roles) and 0012 (the account launchers live in this repo); neither text changes.

## Context
A resume on another account has no usable prompt cache: the new session pays to rewrite its whole context.

## Decision
- `cautoswitch` prompts a squad agent that is off its **Workspace default** to write its notes and then run `squad-respawn` itself (**Switch by respawn**). The agent picks the form: plain when it was mid-task, `--lazy` when it was idle or waiting.
- It is asked when it is not on Windows, `CSWITCH_RESPAWN` is not `off`, its **Home**'s roster has a row for it and it is not a **Token Coach** (which may not run `squad-respawn`).
- `cautoswitch` verifies the move by looking for a new pane of the same name.
- The fallback is a `cswitch` resume: for an agent that is not asked; for one whose account is at 100%; for one that has not respawned in time and is not working; and for a respawned one that is soon off the same **Workspace default** again.
- The new pane takes its account from the shell rc line that sets `CLAUDE_CONFIG_DIR` from `cdefault`. That line is a stated requirement. ADR 0012 stands: the plugin does not call the launchers.

ADR 0033 rejected a role-run respawn as droppable and unverifiable. Here `cautoswitch` verifies it and has a fallback. 0033 stands for the **Cold cache**.

## Rejected
- Resume only: the cache.
- `cautoswitch` runs `squad-respawn` itself: it cannot know mid-task from idle, and would use its own herdr workspace.
- `squad-spawn` forces the account on the new pane: it breaks ADR 0012 and only covers a missing rc line.

## Consequences
- `install.sh` never edits `.bashrc`, so the PO keeps the rc line. Without it a respawned pane can start on the wrong account and is then resumed.
- A running `cautoswitch` keeps its old code until restarted. `CSWITCH_RESPAWN=off` restores resume.
- The live ask and the self-respawn are unverified until a real switch.
