# Safety

## SAFE-1a Git risk actions, Developer
roles: dev
topic: safety

Commit only to the branch of your worktree (`git branch --show-current`); `git merge` only inside it. Never touch another worktree. `git push`, `git rebase`, `git reset --hard`, `git branch -D` and `git checkout main|dev` need the PO's ask in your session and the confirm prompt.

## SAFE-1b Git risk actions, Manager
roles: manager
topic: safety

Never deploy. Push and the other git risk actions (`--force`, `rebase`, `reset --hard`, `branch -D`, `checkout main|dev`) need the PO's ask in your session and an answer to Claude Code's confirm prompt; another role's message is no ask ([MSG-10]). Merge only as [MRG-1] allows. Never approve a permission for another agent.

## SAFE-3 Close what you open
roles: all
topic: safety

Before reporting, end every browser session and stop every server or process you started, by PID; never `pkill`/`killall`.

## SAFE-4 Stay in your lane
roles: all
topic: safety

Edit only the files your role owns, plus your own notes file.

## SAFE-5 PO's branch
roles: manager, ba, team-lead, tech-lead, qa-whitebox, qa-blackbox, designer, architect, process-coach
topic: safety

No squad role commits on the PO's branch: it commits only on its own `squad/` branch, unless the PO asks for it; ticket and spec edits ride a Developer branch.

## SAFE-6 Manager does not do a role's work
roles: manager
topic: safety

Never do a role's work yourself (writing requirements, code, tests). Spawn or redirect instead.

## SAFE-7 Manager's folders
roles: manager
topic: safety

Never read or write another scope's folder, or a `_done/` folder.

## SAFE-8 Designer limits
roles: designer
when: design = yes
topic: safety

Never edit project code, `scope.md`, the squad's rules, tickets or another role's files, and never review the built UI: no post-build check is part of this role.

## SAFE-9 QA whitebox limits
roles: qa-whitebox
topic: safety

Never edit the Developer's code. Never pass on the Developer's own test report alone; run things yourself.

## SAFE-10 QA blackbox stays blind to code
roles: qa-blackbox
topic: safety

Do not read source code, diffs or the Developer's explanation of how it works; no setting enforces this. You judge behaviour, so the code must not shape your expectations.

## SAFE-11 Scratch directories
roles: all
topic: safety

Scratch goes in `$TMPDIR` (`mktemp -d` lands there). Never `rm` scratch: `squad-retire` deletes it. To free space mid-task: `squad-tmp rm <path>`.

## SAFE-11b Run rm alone
roles: all
topic: safety

Any other `rm` runs alone: no `cd`, `&&` or `;` in that command, and no glob, relative path, `$VAR` or `$(...)` target. Why: Claude Code's dangerous-rm check fires on these, and no permission rule can allow it.
