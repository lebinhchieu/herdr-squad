# Two Claude accounts on WSL — handoff

**Source: `tools/claude-accounts/` of the squad repo. Run `bash tools/claude-accounts/install.sh --dry-run` from the main checkout inside WSL, read the plan, then run it with `--force` the first time (it backs the originals up to `.install-backup/`)** (see `README.md`), open a new shell, then `c2 auth login` with your second account. That's the whole setup.

## Commands

| Command | Does |
|---|---|
| `c1` / `c2` | Start Claude on account 1 / 2; args pass through (`c2 --resume <id>`) |
| `c` | Start Claude on the default of this herdr workspace, else the global default |
| `cdefault` / `cdefault 2` / `cdefault --ws [<workspace id|panel number|label>] 2` | Show the effective default here / set the global default / set one herdr workspace's default (ref = id, panel number or label, first match in that order; two equal labels = `ambiguous`, rc 2; the account is the last argument; no ref = the current workspace) |
| `cswitch 1\|2 [pane]` | Herdr only: wait for the pane's Claude to go idle, `/exit`, resume the same session on that account |
| `cwake <pane>` | Herdr only: once the pane is idle (60 s gate), send it ONE short wake prompt; a pane without `SQUAD_NAME` (a person's own pane) or without a live claude is skipped. `cwake --mark <pane>` samples whether the pane has pending work and writes its marker. Called by `cswitch` and `cautoswitch`; rarely by hand |

**Usage pattern:** ask Claude "if 5-hour usage > 90%, run `cswitch 2`". The status-line JSON carries `rate_limits.five_hour.used_percentage` and `seven_day`, so Claude can read the condition.

## How it works

**Account 1 is plain `~/.claude`** with `CLAUDE_CONFIG_DIR` unset — so it keeps using `~/.claude.json`.

- **Account 2 is `~/.claude-2`** with `CLAUDE_CONFIG_DIR` pointing at it. It owns only its login (`.credentials.json`) and `.claude.json`.
- **Everything else is symlinked** to `~/.claude`: `CLAUDE.md`, `settings*.json`, `.mcp.json`, `statusline-command.sh`, `skills`, `plugins`, `hooks`, `themes`, `output-styles`, `agents`, `commands`, `projects`.
- **`projects` being shared** is what makes cross-account `--resume` work and keeps auto-memory identical.
- **The default account** is the global `~/.claude-accounts/default` (`1|2|3`) plus, in herdr, one file per workspace in `~/.claude-accounts/workspace-default/<workspace id>`. `c` reads them on every call (workspace first, else global); your shell rc exports `CLAUDE_CONFIG_DIR` from the effective default at startup, so plain `claude` — and `herdr agent start --kind claude` — follow it in shells opened afterwards.

## Default account per herdr workspace (design decision, 2026-10-17)

- **Decision (PO, E1 = a):** the default Claude account is per herdr workspace (`HERDR_WORKSPACE_ID`). Running `c1`/`c2`/`c3` (also through `cswitch`) sets that workspace's default; the global `~/.claude-accounts/default` is the fallback outside herdr and when a workspace has no entry, and `cdefault N` still sets it. `cautoswitch` only writes workspace defaults.
- **Storage:** `~/.claude-accounts/workspace-default/<workspace id>`, one file per workspace holding `1|2|3`, written atomically; entries of workspaces that `herdr workspace list` no longer shows are deleted on the next write.
- **Known limit:** a herdr server restart could reuse an id and hand its old default to a new workspace.
- **Panel token:** each workspace-default write also runs `herdr workspace report-metadata <id> --source claude-accounts --token account=c<N> --seq <epoch ms>` (display-only; never a rename; a failure or a hang of more than 3 s changes nothing). The herdr spaces panel shows it through `$account` in `[ui.sidebar.spaces] rows` of the herdr `config.toml` (`%APPDATA%\herdr\` on Windows, `~/.config/herdr/` elsewhere). `install.sh` adds that row when the config has no `[ui.sidebar.spaces]` section; it never edits an existing one and prints `manual:` when yours lacks `$account` (`herdr server reload-config` reloads the config). The token is readable in `herdr workspace get|list`. `cdefault N` (global) reports nothing.
- **Consequences:** the `claude-accounts` skill and this file described one global default, so both are updated by T5. A workspace with no entry falls back to the global default; set each live workspace before starting `cautoswitch` and run `--once --dry-run` first.
- **Settled (PO, E2 = a):** the PO starts `cautoswitch` by hand in a herdr tab; there is no autostart.

### Hazards

- **Restart `cautoswitch` after install:** it is a long-running python process; an `install.sh` run replaces the file on disk but the running tick loop keeps the old code (no wake step) until restarted. `cwake`, `cswitch` are read fresh each call.
- **No workspace file = global default.** On a machine where panes already run on other accounts, run `cdefault --ws <ws> <N>` for each live workspace (ids from `herdr workspace list`), then `cautoswitch --once --dry-run`, before the first real tick; otherwise it moves every off-global pane.
- **Panel token, not observed:** the spaces panel itself, and whether a cold herdr restart drops the tokens (they would come back at each workspace's next default write). A workspace with no default write yet shows nothing.
- **In herdr, `cdefault N` changes only the global file**, not the current workspace; use `cdefault --ws N` (current workspace) or `cdefault --ws <ws> N`.

## Autoswitch: which account is next (rule decided 2026-11)

Trigger is unchanged: the workspace default's 5h usage is `>=` the threshold (default 90). The choice is made by `pick_next()` in `bin/cautoswitch`, among the other accounts:

1. **Weekly ranking.** An account is in it only if its 7d used is `<= 95%` and its weekly reset time is known. A reset time in the past counts as 1 hour; a missing one (`r7` = `0`, or no `resets_at`) gives no weekly score, so the account is only in step 3.
2. **Score** = `(100 - 7d) / hours until the weekly reset`, highest first. Example: 50% left with 25 h to reset (2.0 per hour) beats 100% left with 100 h (1.0 per hour). If the top account has 5h `< 60%`, switch to it.
3. **5h order.** Otherwise take the account with the lowest 5h among all other accounts, even when every 5h is above 60%. It skips accounts with 7d at 100% or more; an account with 7d above 95% can only win here.

- **Guard:** never switch to an account whose 5h is not lower than the current account's 5h (it also holds for step 2). If none is lower, stay and log `... but no other account has a lower 5h and a 7d under 100%; staying.`
- **Ties:** higher score, then lower 5h, then lower account number.
- **Log:** the `setting` / `[dry-run] would set` line names the reason: `weekly rank, score X.XX/h` or `5h order`.
- **Data:** `usage()` returns `(5h, 7d, week reset epoch or None)`: live from `seven_day.resets_at` (ISO string), cache from field `r7` of `usage-N` (`0` = unknown).
- The Windows tool `windows/autoswitch.py` keeps its own old rule.
- A running `cautoswitch` keeps the old rule until it is restarted (see Hazards).

## Autoswitch: who is woken after a switch (built 2026-10-23)

**Rule (PO, E1): every off-default squad pane moves to the new account silently; only a pane with pending work is woken, once, after its workspace's batch is back.** A bare `--resume` sends no prompt, so an idle pane is not asked anything.

- **Squad agents are not moved this way at once:** see "a squad team moves together" below.
- **Move:** `cautoswitch` runs `cswitch` on each off-default squad pane, one after the other, at most `MAX_INFLIGHT` at once (see "Skipped panes" below). `cswitch` never wakes. It waits for `--until idle --until done`, so `/exit` is never typed into a `blocked` permission dialog; a pane that does not get idle/done in `CSWITCH_WAIT_MS` (2 min from `cautoswitch`, 10 min manual) is skipped, not exited.
- **Pending work** is sampled by `cwake --mark` from the pane's session transcript (`~/.claude*/projects/<cwd>/<session>.jsonl`, last 200 lines), herdr `agent get` and `messages.jsonl`. A pane is pending when ANY of:
  1. **Cut off:** herdr says `blocked`, or the last assistant record is a `tool_use`, or a user record follows the last `end_turn`. Sampled by `cswitch`'s detached block right after the pane went idle/done and before `/exit`, so a pane that was only mid-turn when the tick started (it finishes its turn first) is not marked.
  2. **Failed send:** the pane's own transcript has a `SendMessage` whose result failed (`toolUseResult.success == false`, or the result text is JSON with `success:false`, or `is_error:true`) since the batch started (first `-> account` line of the workspace in `cswitch.log`, at most 30 min old), with no later successful `SendMessage` to the same recipient. Sampled by `cautoswitch` after the batch, because failures happen while other panes are down.
  3. **Unanswered message:** `messages.jsonl` (`SCOPE_DIR`, else `GOAL_DIR`, else `SQUAD_DIR` of the pane) has a row `to == <name>` newer than the pane's last `end_turn`.
- **Marker:** a pending pane gets `~/.claude-accounts/wake-pending/<pane>` = `epoch name reason` (reasons `blocked`, `cut-off`, `failed-send`, `unanswered-message`, comma-joined). A marker older than 30 min (from its first write) is deleted unsent with a log line. Keep the dir: the installer treats it as state.
- **Wake:** `cautoswitch` runs the wake step after its per-pane loop, per workspace. It skips a workspace while one of its panes is inside the 15 min "cswitch in flight" window; it samples clause 2 for each pane that is back on target; then calls `cwake <pane>` for each marked pane that is back, oldest marker first, `CSWITCH_WAKE_GAP` seconds apart (default 3). A pane whose move `FAILED` or is still off-default keeps its marker, is not woken, and does not hold up the others; the next tick retries the move and wakes it only if it is back within the 30 min.
- **`cwake <pane>`:** `herdr agent wait <pane> --until idle --timeout 60000` (override `CWAKE_TIMEOUT_MS`); idle → `herdr agent prompt` with the wake text, log `<ts> <pane> <name> wake sent`, marker deleted. Not idle in 60 s → no prompt, log `WAKE SKIPPED <pane> state=<s>` and `... wake skipped`, marker deleted, no retry. No `SQUAD_NAME` (a person's own pane) or no live claude (retired) → skipped and logged, never prompted. The `(<old> -> <new>)` account numbers are in the text only when this `cautoswitch` process did the move.
- **Wake text:** "Your Claude account changed (1 -> 2) and this session was resumed. A message sent to you or by you in the last minutes may have failed ("not reachable"). Resend what failed and carry on; if nothing is pending, answer with one line." `CSWITCH_WAKE_TEXT` replaces it.
- **Switches:** `CSWITCH_WAKE=on` (default) | `off`. `off` = the old behaviour: move every off-default pane, sample nothing, write no marker, wake nobody (`cwake` does nothing). Set it in the `cautoswitch` tab's environment. `cautoswitch --dry-run` writes no marker and sends no prompt.
- **Fail direction:** an unreadable transcript, `messages.jsonl` or herdr call = not pending, one line in `cswitch.log`; it never wakes everyone.
- **Relayed sends:** a failed `SendMessage` that `squad-log-message` delivered through herdr (`via: herdr` in `messages.jsonl`, ADR 0053) does not count for clause 2, so no agent is told to resend it.
- **Not built:** no wake from `cswitch`; no PostToolUseFailure hook (a failed send is read from the sender's transcript instead); no task-file signal (an idle Dev waiting on QA would always look pending).

### Unverified until a live sample

- **Bare `--resume` cost:** not measured. Expected: the resume loads the local transcript and waits at an empty prompt with no model call. If it did cost a turn, it costs the same for every moved pane; the rule only avoids a second turn on idle panes.
- **Clause 2 on a live batch:** the failure shape (`toolUseResult.success:false`, no `is_error`) was read from a real failed `SendMessage` in a transcript from 2026-10-16 and is covered by stub tests, but clause 2 has not yet fired in a real account switch. The `blocked` herdr row used in the tests is `.derived` (no real one was on disk).
- **Whole chain on live panes:** all tests use stub `herdr`/`claude`; no live pane was touched.

### PO live-probe checklist (first real batch)

1. Throwaway pane first: start a squad-style claude (`SQUAD_NAME` set; no `SCOPE_DIR`/`GOAL_DIR`/`SQUAD_DIR`, so it is no team member) in a spare herdr pane of the workspace, off the workspace default.
2. `cautoswitch --once --dry-run`: it prints the tick status line (`HH:MM:SS ok: <ws> -> cN ...`) and `[dry-run] would cswitch ...` for that pane (plus `[dry-run] would set ... default` if over the threshold); `cswitch.log` gets no `wake`/`WAKE` line and `ls ~/.claude-accounts/wake-pending` is unchanged.
3. Pick one **idle** pane. Run `~/.claude-accounts/usage-popup.sh` (or `squad-usage`) and note the totals; run the real tick (`cautoswitch --once`; it starts no team move, so a squad pane with a home is only logged `not moved`); after the pane is back, compare again. No increase beyond the move itself = a bare `--resume` costs nothing.
4. `grep -E 'wake|WAKE' ~/.claude-accounts/cswitch.log`: only panes that had pending work show `wake sent`; idle panes show nothing; your own panes never.
5. Clause 2 live sample: from a squad pane (the sender) message a pane that is down during the batch (the send fails with "not reachable"). The marker is deleted at the wake and the `wake sent` line carries no reason, so prove clause 2 one of two ways: (a) any time after the batch (the transcript survives the wake), run `cwake --mark <sender pane> --clauses 2 --since <epoch of the first `-> account` line in cswitch.log>` and `cat ~/.claude-accounts/wake-pending/<sender pane>`: it must end in `failed-send`; then `rm` that marker, or the next tick wakes the sender again; or (b) after the real tick, read the sender's transcript for the failed `SendMessage` (`toolUseResult.success:false`) and check the sender's pane received the wake prompt while it had no cut-off turn or unanswered message (otherwise `wake sent` could come from clause 1 or 3). Report whether it fired.
6. Rollback if wrong: restart `cautoswitch` with `CSWITCH_WAKE=off`.

## Autoswitch: a squad team moves together and respawns (built 2026-12-11)

A resume replays the whole session on the new account with a cold cache, and each account has its own session list, so agents moved one at a time cannot reach each other. The squad panes of a herdr workspace save notes, hold and then all move. Manual `cswitch` still resumes; `cautoswitch` never moves a pane without `SQUAD_NAME`. **The live prompts and the self-respawn are UNVERIFIED until a real switch** (tested with stubs only).

- **When:** not Windows and `CSWITCH_RESPAWN` is not `off`; else every off-default pane is resumed as above.
- **Off while a pair is open** (Windows too): a workspace whose Manager has a pair scope (`mode: pair`) with a task that has not passed keeps its default and no pane moves. The log says `off in <ws>: pair ...`; at the threshold one herdr notification asks to turn the pair into a team. `cswitch` and `cdefault` by hand still work.
- **Members:** every squad pane of the workspace that is off the default and has a home (`SCOPE_DIR`, else `GOAL_DIR`, else `SQUAD_DIR`). A later one joins, a closed one leaves. A pane without a home is resumed as above.
- **Hold ask** (`herdr agent prompt`, once per member, starts `ACCOUNT SWITCH: `): names who the team waits for (working or blocked), says start nothing new, write `<home>/roles/<name>.notes.md`, end the turn, wait for the go. Idle or done: "save notes now, then hold"; working or background work: "finish the current step, then save notes and hold". `blocked` or state unknown: no prompt; a blocked member gets one `herdr notification show` per move.
- **Ready:** asked, idle or done, no background work, notes newer than the ask. A working or blocked member is waited for with no time limit. Idle without notes for `CSWITCH_NOTES_WAIT` seconds (default 600): ready, and resumed.
- **`<home>/switch.hold`:** `{"until": now + 900, "names": [members not yet given the go]}`, rewritten each tick while a member of that home is in a move or being resumed (a resumed one until it is on the default, at most `CSWITCH_NOTES_WAIT`), removed when none is. The watchdog stays silent on that home and `squad-spawn` refuses (names in the list may not respawn). A dead `cautoswitch` leaves a hold that expires.
- **Go,** when every member is ready: first those that were not working at the ask, then, once each of them is on a new pane or has fallen back, the rest. The go prompt (starts `ACCOUNT SWITCH: go`) says `squad-respawn <name>` (was mid-task) or `squad-respawn <name> --lazy` (was idle or waiting). A Process Coach (`SQUAD_ROLE` `process-coach`, or `token-coach` from a pin before 0.12.0; it may not run `squad-respawn`), a pane with no roster row and an idle member without notes get no go: they are resumed with `cswitch` (`MAX_INFLIGHT` = 2 applies to these resumes only, not to asks or respawns).
- **Fallback to `cswitch` resume:** not moved `CSWITCH_NOTES_WAIT` after its go and not `working`; its account is at 100% (5h or 7d): before the go there is no hold and the whole team is resumed; or it was respawned within the last hour and is off the same default again (loop guard, logged). A name that fell back is not asked again until it is back on its default.
- **Release:** a member that was told to hold and does not respawn (resumed with `cswitch`, or on the default again because it flipped back) gets one prompt starting `ACCOUNT SWITCH: go`: carry on with what you held, no respawn. Sent once the workspace has no open move, to a pane on the default that is not blocked or unknown (else a later tick). A resumed pane with cut-off work can get both this and the wake prompt.
- **`--once`** starts no team move (nothing would send the go): such members are logged `not moved` and left where they are. A member on a full account is still resumed.
- A default that changes mid-move asks the members again; one already given its go is left to respawn.
- While a move is open the workspace gets no wake step; while a move is open, a resume included, the loop sleeps at most 60 s.
- **An agent with its own account** (`squad-spawn --account N`, ADR 0055): its pane has `SQUAD_ACCOUNT=N`, `cdefault` prints that first, so the rc line below starts Claude there. `cautoswitch` skips such a pane. `caccount N` is the check made before the spawn.
- **Required shell rc line:** a respawned pane gets the herdr server's environment, so `~/.bashrc` must set `CLAUDE_CONFIG_DIR` from the workspace default (`cdefault` prints it; account 1 = unset). `install.sh` never edits `.bashrc`. Without it the new session lands on the wrong account, is resumed, and `cswitch.log` says to check the line. The line in use:

  ```bash
  d=$("$HOME/.claude-accounts/bin/cdefault" 2>/dev/null); case "$d" in 2|3) export CLAUDE_CONFIG_DIR="$HOME/.claude-$d" ;; *) unset CLAUDE_CONFIG_DIR ;; esac; unset d
  ```

- **Deploy:** a running `cautoswitch` keeps the old code: restart it after the merge, then run `cautoswitch --once --dry-run` (it logs `would ask` and prompts nothing). At the first real switch read `cswitch.log` (`asked:`, `go:`, `respawned:`) and check the account of the new panes. A scope pinned to a plugin below 0.10.10 has no `--lazy`: that respawn fails and the pane is resumed. Rollback: restart with `CSWITCH_RESPAWN=off`.
- **State** is in memory: a restart starts the move again (a second hold ask is harmless; it says to ignore it when already on the new account).

## Skipped panes: background work, prompts, stuck panes (built 2026-11-04)

**`cswitch` never `/exit`s a pane that is busy. It logs `skipped:` and exits 75 (EX_TEMPFAIL); `cautoswitch` retries it later with a backoff.**

- **`cswitch` check, before it detaches:** `herdr agent get` is busy when `agent_status` is `blocked` or `.tokens.bg` is not empty (`⏵ 1 shell`, `⏵ 1 monitor`). Busy = log `<ts> <pane> skipped: busy (<status>, <bg>)` (`-` when bg is empty, `?` when the lookup failed), print it, exit 75. No `-> account` line and no restart. A failed lookup counts as not busy (the old behaviour).
- **In the watcher (after it detaches):** the same check runs again after the wait. `herdr agent wait` timing out (a subagent keeps the pane `working`, or it is `blocked`) also skips. The wait is `CSWITCH_WAIT_MS`: 120000 (2 min) when `cautoswitch` started the `cswitch` (it sets the env from its `SWITCH_WAIT_MS`), 600000 (10 min) for a manual `cswitch`. The watcher's exit code is not seen by anyone; the log line is the result.
- **Dialog net:** `herdr agent prompt "/exit"` failing (`agent_blocked`) = skip. While waiting for claude to exit, if `herdr pane read` shows `Background work is running`, `cswitch` sends **Escape** ("Stay") and skips. It never answers 1 (stops the work) or 2 (detaches the session).
- **`cautoswitch` loop:** `SHORT_WAIT = 60` s per pane (looks at `cswitch.log` every 5 s), then it moves on; the pane stays pending. `MAX_INFLIGHT = 2` switches at once (a pane between `/exit` and relaunch counts); the rest log `deferred: ... 2 switches already in flight`.
- **Backoff:** a pane whose result is `skipped:` or `FAILED` is retried after 2, 4, 8 ... ticks, at most 10 (`BACKOFF_CAP`); the loop logs `backoff: <name>(<pane>) <why>; miss N, next try in D ticks`. A `done` resets it. **A pane skipped as busy (`working`, `blocked`, background work) does not wait the backoff out:** it is retried at the first tick that sees it idle or done with no background work, and the loop sleeps at most 60 s while one waits. A skip of a pane that already looked quiet (`(idle, -)`, `(done, -)`), a skip at the "Background work is running" dialog (the line ends `at /exit`) and a `FAILED` keep the backoff. A result that comes after the 60 s window (the 2 min timeout skip) is read at the start of the next tick, so it counts too. The state is in memory only: restarting `cautoswitch` tries every off-default pane at once, which is safe (`pending()` still guards a running switch).
- **Side effect on the wake step:** `wake_step` skips a workspace while any of its panes is still `pending()` (15 min window), so one hung pane holds the wake of its workspace, not the loop. A skip before `/exit` writes no wake marker (it comes before `cwake --mark`); a skip at the dialog net comes after it, so that pane may keep a marker until the 30 min expiry.
- **Short wait for `cautoswitch`:** a pane that stays `working` (a subagent) holds its slot for `SWITCH_WAIT_MS` = 120000 (2 min), not 10 min; then the watcher logs `skipped: busy (working, -)` (exit 75), the slot is free, the next pane switches, and the skipped pane is retried once idle (or by the backoff). A manual `cswitch` still waits 10 min. A `blocked` pane is skipped at once, so it takes no slot.
- **No transcript:** a lazy-respawned session that was never messaged has no `<session>.jsonl`, so `cswitch` starts it with `--session-id <id>` instead of `--resume` (which fails with "No conversation found" and leaves a bare shell).
- **Read it:** `grep -E 'skipped|backoff|deferred' ~/.claude-accounts/cswitch.log`.

## Agent skill

**The `claude-accounts` skill teaches any agent what c1 / c2 mean**, so "switch to c2" or "make c2 the default" just works.

- **Where:** `~/.claude/skills/claude-accounts/SKILL.md` — shared by both accounts through the `skills` link.
- **Getting it into WSL:** the `cp -r .../skills` step in Notes below brings it along.
- **What it covers:** the commands, how to read usage before a conditional switch (`~/.claude/statusline-input-debug.json`), how to tell which account a session is on, and the gotchas.
- **WSL tweak:** it lists Windows paths too (`~/.claude-b`, PowerShell, hardlinks); on WSL account 2 is `~/.claude-2`, as the skill already notes.

## Herdr usage popup

**Press `prefix+u` in Herdr for a popup with both accounts' 5h / 7d usage and reset times — fetched live, no running session needed.**

- **Live source:** `~/.claude-accounts/usage-popup.sh` calls `https://api.anthropic.com/api/oauth/usage` (header `anthropic-beta: oauth-2025-04-20`) with each account's `accessToken` from `<config dir>/.credentials.json`. An expired token is renewed first by running `claude -p /usage` under that account (no model call; the process is stopped once the token is renewed).
- **Expired token:** not refreshed on purpose (refresh could rotate the token out from under Claude Code); the popup says so and falls back to the cache.
- **Fallback cache:** `statusline-command.sh` backgrounds `~/.claude-accounts/record-usage.sh SESSION_ID FIVE FIVE_RESETS WEEK WEEK_RESETS`, which writes `usage-1|2`.
- **Binding:** a `[[keys.command]]` `type = "popup"` entry in Herdr's `config.toml`.
- **WSL:** copy `record-usage.sh` and `usage-popup.sh` from `/mnt/c/Users/84084/.claude-accounts/`, change `python -I` to `python3 -I` and `~/.claude-b` to `~/.claude-2` in the popup, and add the binding to `~/.config/herdr/config.toml` with `command = "~/.claude-accounts/usage-popup.sh"`.

## Differences from the Windows version

- **Symlinks instead of hardlinks.** Windows needed admin for file symlinks, so it used hardlinks plus a re-link-on-launch step. WSL doesn't, so that step is gone.
- **Folder renamed** `~/.claude-b` → `~/.claude-2`.
- **`python3`** instead of `python`; no `cygpath`/`mklink`.
- **No PowerShell launchers.** Windows also has `~/.claude-accounts/claude-accounts.ps1` (dot-sourced from both PowerShell profiles; no `cswitch`). WSL only needs bash.

## Background work (repro 2026-11-04)

claude 2.1.318, herdr 0.9.5, auto mode. Throwaway panes `repro-*` only (split from the dev pane, cwd a `mktemp -d`, all closed after; no cswitch run on any pane). Evidence: scope `tasks/01/evidence.md`.
Commands: `herdr pane split --pane $HERDR_PANE_ID --direction right --cwd $D --no-focus`; `herdr agent start repro-X --kind claude --pane $P [-- --permission-mode auto]`; `herdr agent prompt $P "<text>"`; `herdr agent get $P | jq .result.agent`; `herdr agent wait $P --until idle --until done --timeout N`; `herdr pane read $P --source visible --lines 14`; `herdr pane send-keys $P Enter|Escape|Down`.

| Case | herdr status at prompt | `agent get` .tokens.bg | `agent wait idle/done` | `/exit` typed |
|---|---|---|---|---|
| Monitor (quiet) | idle (flaps working/idle/done if it emits events) | `"⏵ 1 monitor"` | exit 0, 0 s | dialog, status `blocked` |
| Background shell | done | `"⏵ 1 shell"` | exit 0, 0 s | dialog, status `blocked` |
| Subagent | `working` (steady) | null | timeout, exit 1 | `prompt` accepted, dialog, status stays `working` |
| Permission prompt | `blocked` | null | timeout, exit 1 | `agent prompt` fails: `agent_blocked`, `/exit` never typed |

Cause A is real for blocked panes and a running subagent (wait times out, cswitch goes on). Cause B is real for all three kinds of background work: the docs said a shell shows no dialog; it does. Cause C follows from A and B (log: 9 x `agent_blocked`, then 120 s `did not exit`).
Wait on timeout: stdout `{"error":{"code":"timeout",...}}`, exit 1. cswitch discards both.

### Background-work dialog
Text: `Background work is running` / `The following will stop when you exit:` then one line per task (`monitor · ...`, `shell · ...`, `subagent · ...`) / `1. Exit and stop tasks` `2. Move to background and exit` `3. Stay` / `Enter to confirm · Esc to cancel`.
- Enter (1): claude exits at once, rc 0; the shell/monitor/subagent is stopped. This is the data loss of the 2026-11-04 live case. `pgrep` showed the task's sleep process gone within 3 s (monitor and subagent cases).
- Down Enter (2): pane returns to the shell, prints `backgrounded · <id>`; the session lives on as a `claude agents` background session and the shell keeps running. `claude --resume <sid>` then shows `1 shell` again, but its `/exit` lands in the agents view (`describe a task for a new session`), not at the shell. `claude stop <id>` stopped the session and left the shell child running (killed by PID). Not usable for cswitch.
- Esc (3, "Stay"): dialog closes, status back to `done`, shell still alive. This is the safe answer.
- Dialog status: `blocked` for shell/monitor, `working` for a subagent. Status alone does not show it; `pane read` does.

### Detection (what the repro recommended; `cswitch` now does it, see "Skipped panes")
1. After the wait, `herdr agent get $pane`: busy if `.result.agent.agent_status` is not idle/done, or `.result.agent.tokens.bg` is non-empty (`⏵ 1 shell`, `⏵ 1 monitor`; subagent shows as `working`). The wait result (exit 1) alone also means busy. Not the process tree: a shell is a child of claude (`pgrep -P`), but so are MCP servers and foreground tools.
2. Net after `herdr agent prompt "/exit"`: if it fails (`agent_blocked`) or `herdr pane read $pane --source visible --lines 14` contains `Background work is running`, send `Escape`, log, skip. Never answer 1 or 2.
3. Log `skipped: busy (<status>, <bg>)`; exit 75. `cswitch` returns before its watcher runs (nohup), so check 1 also runs synchronously before detaching and returns 75 there; `cautoswitch` reads the `skipped:` line from the log.
4. Status is racy: a Monitor that emits events flipped working/idle/done and one `wait` returned `done` while the monitor ran. Check 1 can pass wrongly; check 2 is the net.

Untested: the same dialog on account 2/3 (not touched, no cswitch run); a Monitor/shell started while the `/exit` is typed (race).

## Notes

- **WSL's `~/.claude` is separate from Windows'.** Your skills, `CLAUDE.md`, settings and memory are not there yet. Copy them first (e.g. `cp -r /mnt/c/Users/84084/.claude/{CLAUDE.md,settings.json,skills,output-styles} ~/.claude/`), then run the installer. Windows paths inside `settings.json` (status line, hooks) will need rewriting for Linux.
- **Per-account leftovers:** MCP servers added later via `claude mcp add` (user scope) live in each account's `.claude.json`, so they don't sync. Since `settings.json` is shared, `model` / `env` in it apply to both accounts.
- **`cswitch` and `cautoswitch` are tested against stub `herdr`/`claude`, not on a live switch.** The busy cases (shell, monitor, subagent, permission prompt) were seen live in the repro below; a full account switch on a live pane was not re-run after the skip change. Try it on a throwaway pane first; it logs to `~/.claude-accounts/cswitch.log`.
- **Terms of service:** using two subscriptions to get around usage limits may get either account flagged — your call.
