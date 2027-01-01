# 0055: An agent runs on another account only when Chieu asks

Status: accepted (Chieu, 2027-01-01). Amends 0012 (the plugin now runs one launcher, `caccount`) and 0053 (a message can wait). 0042 and 0043 stand for every agent without an asked account.

Seen in: a product scope outside this repo, 2026-12-17 (ADR 0053): its one account was full, so the whole team had to move.

## Context
- All agents of a herdr workspace run on its **Workspace default**. `cdefault`, read by the shell rc, decides it for every new pane.
- Chieu wants the squad to work as it does by default, and to name an account for a specific task in the Manager's session. When that account cannot work, the Manager must come back with choices.
- The three accounts are not equal (one Team plan, two Pro plans), so which one sees a project is Chieu's choice.

## Decision
- **On request only.** The ticket line `Account: N` (a Developer) or `--account N` on `squad-spawn` or `squad-respawn`. Nothing picks an account by itself.
- **How it reaches the pane:** the environment variable `SQUAD_ACCOUNT`. `cdefault` prints it first, so the rc line needs no change. `squad-spawn` then checks that the session is listed under that account, and closes it when it is not.
- **It stays:** recorded in `roles/<agent>.overrides`, so a respawn keeps it. `cautoswitch` skips the pane. The tab label shows `c<N>`.
- **Checked first:** `caccount N` (login, 5h and weekly usage). An account that cannot work refuses the spawn before anything is made. There is no fallback to another account.
- **It stops later:** the watchdog sees the limit or login error as the agent's last answer and tells the Manager once per session. The Manager asks Chieu ([SPAWN-14]).
- **Messages:** as in 0053. New: a message to a pane that is starting or blocked on a dialog waits in `<home>/relay/`, and the watchdog types it later. With two accounts as a normal state, that must not depend on the sender trying again.

## Alternatives rejected
- The spawn picks the account with the most free quota, or a list of accounts per squad: offered, Chieu wants to ask per task.
- `squad-spawn` sets `CLAUDE_CONFIG_DIR` on the pane: the rc line overwrites it.
- Falling back to the default account on a refusal: the work would run where Chieu did not ask for it.

## Checked live, 2027-01-01
A Developer on account 3 and a QA on account 2 (Haiku) sent each other one message each way; both were logged. A Developer asked for account 2 that came up on account 3 was closed before its first prompt. Not checked live: the pane variable through the installed `cdefault` (it needs the merge), a real limit, and a queued message.

## Known limits
- The agents of a pair are subagents of the Manager and share its account.
- A scope pinned to an older plugin does not know `--account` until `/squad:squad-process-update`.
- On Windows the PowerShell profile reads `SQUAD_ACCOUNT`, but this was not run on Windows.
