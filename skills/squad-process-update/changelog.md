## v58 — 2027-01-01

Plugin 0.14.2. `squad-report` reads the task events (ADR 0014, addendum). No rule changed.

changed:
- `squad-report`: hand-ins, verdicts, returns, passed tasks and the time and cost per task come from what `squad-task` recorded; messages are the fallback for a task with no events. why: a scope with no QA showed 0 passed tasks and booked each task's work to another one, and the Coach keeps or removes rules on these numbers.
- One failed hand-in is one return, however many checkers fail it. A QA still checking that hand-in counts as check, not as rework. A task is passed when every QA on it has passed the last hand-in. `5` and `05` are one task.
- `squad-report status` says stale when task events were added since the report.

A per-task number of a report made before this version does not compare with a new one. An overlay rule whose metric is returns, check turns or cost per passed task needs its baseline read again: rebuild the old scope's report with `squad-report <scope> --no-html --out <other folder>` while its transcripts exist.

Deploy (Chieu): merge; `claude plugin update` to 0.14.2; run `/squad:squad-process-update` for each squad. Rollback: revert the merge.

## v57 — 2027-01-01

Plugin 0.14.1. The watchdog restarts a cold Manager again after its session moved. No rule changed.

changed:
- `squad-watchdog`, `squad-respawn`: a roster session that differs from the one herdr reports is corrected, with one log line (`roster: ... corrected`). why: after `claude --resume`, `/clear` or `herdr agent rename` the cold pass read a dead session and skipped the agent in silence.
- `squad-respawn`: a respawn the watchdog started looks again before it closes the old pane, and keeps the old session when it works or got a prompt. why: a pane was closed 2 s after Chieu typed into it.
- `hooks/herdr-bg`: a shell that ends with `[killed]` is dropped. why: it showed as running for days, and the cold pass skips an agent with a running shell.
- `/inbox`: works in a Manager session resumed by hand (found by its roster session, like the hooks). A session that carries a squad name but is not in the roster says so once and names `squad-respawn <name>`.

Deploy (Chieu): run `/squad:squad-process-update` for each squad; restart a running watchdog (it keeps its old code).

## v56 — 2027-01-01

Plugin 0.14.0. One task or role can run on another Claude account when the PO asks (ADR 0055). Without a request nothing changes.

changed:
- `squad-spawn --account N`, `squad-respawn --account N|default` and the ticket line `Account: N`: that agent runs on account N and keeps it across respawns. An account that cannot work (no login, limit reached) refuses with exit 3 before anything is made. The tab label shows `c<N>`. why: the PO wants to name an account for a task.
- SPAWN-13 (Manager), SPAWN-14 (read on demand), SPAWN-15 (Team Lead): how a request is carried out, and that the Manager tells the PO with choices when the account cannot work. why: it must never move to another account by itself.
- `squad-watchdog`: tells the Manager once when an agent on an asked account stops on a limit or a login error. It also types messages that could not be delivered yet (`<home>/relay/`).
- `squad-log-message`: a message to a teammate on another account whose pane is starting or blocked is queued, not lost.
- `caccount`, `cdefault`, `cautoswitch` (not part of the plugin): the account check, the pane's own account first, and auto-switch skips such a pane.

Deploy (Chieu): merge; run `tools/claude-accounts/install.sh`; restart a running `cautoswitch`; run `/squad:squad-process-update` for each squad.

## v55 — 2026-12-31

Plugin 0.13.5. A message between two accounts goes through herdr (ADR 0053).

changed:
- `squad-log-message` (with the new `squadrelay.py`): when SendMessage fails, the text is typed into the recipient's pane with `herdr agent prompt`, under a line that names the sender and says it is not the user. It is logged and recorded like a sent message (`via: herdr`); the sender is told whether it arrived. Only to a live name on a roster of the squad. why: while an account switch waits for a busy agent, the team is on two accounts, and SendMessage does not cross them.
- CORE-2 (all): send even when `ListAgents` does not show the name; CORE-5 is shorter to make room. why: an agent on the other account is never listed.
- `cwake` (not part of the plugin): a relayed message no longer counts as a failed send. why: the agent would be told to send it twice.

Deploy (Chieu): merge; run `tools/claude-accounts/install.sh`; run `/squad:squad-process-update` for each squad.

## v54 — 2026-12-30

Plugin 0.13.4. `hooks/herdr-bg` sees background shells on Windows and from the PowerShell tool. No rule changed.

changed:
- `hooks/herdr-bg`: also looks in `claude/` (no uid), under `%LOCALAPPDATA%\Temp` too, and records PowerShell background shells; `hooks.json` matches `PowerShell`. why: on Windows every background shell was dropped, so the watchdog counted a Developer waiting on a test run as idle and started a PC sleep.

Deploy (Chieu): run `/squad:squad-process-update` for each squad; a running session gets the new matcher only when respawned.

## v53 — 2026-12-29

Plugin 0.13.3. Auto-switch is off while a pair is open (ADR 0043, amendment).

changed:
- SIZE-27 (Manager, lone scopes): when the PO wants auto-switch in a workspace with an open pair, ask them to leave the pair first. why: a pair is for small tasks, and two pair Managers went 66 and 123 minutes without a quiet minute to be moved in.
- `cautoswitch` (not part of the plugin): a workspace with an open pair keeps its account and no pane moves; at the threshold one herdr notification asks to turn the pair into a team. why: same.

Deploy (Chieu): merge; run `tools/claude-accounts/install.sh`; restart `cautoswitch`; run `/squad:squad-process-update` for each squad.

## v52 — 2026-12-28

Plugin 0.13.2. The watchdog fits a pair scope (ADR 0052). No rule changed.

changed:
- `squad-watchdog`: a pair scope gets no idle nudge, blind note or fallback, only the Manager's cold-cache lazy respawn. While `sleep on`, a stalled pair sends its Manager one reminder before the PC sleeps. An idle squad agent with a running subagent now holds the sleep. why: six pair scopes were told `nobody has worked for 20 minutes` while the Manager's subagents worked.

## v51 — 2026-12-28

Plugin 0.13.1. A lean start keeps the user's own CLAUDE.md. No rule changed.

changed:
- `squad-spawn`: each role reads the user's `CLAUDE.md` (`<config dir>/CLAUDE.md`, copied at every spawn). `settings/lean.json` takes `"claude_md": false` to leave it out. why: rules the user set for every session, such as the reply style, did not reach squad sessions.

## v50 — 2026-12-22

Plugin 0.13.0. Less coordination (ADR 0048): a small lone scope runs as a pair, with no Team Lead or Coach, and an unsure role stays out of the team. Reports use list prices. Rules SIZE-25, SIZE-26 and SIZE-27 are new; SIZE-1, START-19 and START-19c changed. The dashboard (`squad-board`) and its demo are removed (ADR 0049). `squad-task handin`, `pass` and `fail` check and record a task's state (ADR 0050), and the watchdog names the next step and who owes it (ADR 0051); rules REV-12, REV-13b, REV-13c, REV-13d, REV-19b, REV-1b and LC-27 changed.

changed:
- SIZE-25, SIZE-26, SIZE-27 (new, Manager, lone scopes): at most 3 small tasks in one repo with no risk flag, no screen change and clear AC run as a pair of the Manager's own subagents; how to run it, and when to turn it into a team. why: the Team Lead was 11% of product spend since 2026-11-21, and a pair matched the squad on small tickets.
- SIZE-1, START-19: when unsure, leave the role out ([SIZE-13] adds it late); a risk flag still adds its roles. why: "when unsure, add the role" filled small teams.
- `squad-path-guard`: a subagent of the Manager may write in this squad's worktrees. `settings/manager.json` allows `git add`, `git commit`, `squad-task` and `squad-evidence`. why: the pair's Developer runs inside the Manager's session.
- `templates/report/config.json`: list prices, with `claude-opus-5-6` and `claude-sonnet-5-6` added. why: 5.6 was priced as Opus 5 and Sonnet 5, and the fitted 5.5 prices had reads too dear and writes too cheap. Costs in new reports do not compare with older ones.
- `squad-board`, `squad-board --demo`, `templates/board/` and their tests are deleted. why: Chieu does not use the dashboard.
- `squad-start` no longer prints a `squad-board` line on stderr; the `/squads` pane no longer offers the Board command, and its rule 1 step reads `Cannot read <source>`. why: the command is gone.
- START-19c: the three plan fields stay; the text no longer names the board. why: same.
- Shared code moved: `squadboard_list`, `_agents`, `_git`, `_time` are now `squadfacts`, `squadagents`, `squadgit`, `squadtime`. why: the `/squads` pane and the watchdog use them.
- REV-12, REV-13b, REV-13c, REV-13d, REV-19b, LC-27: run `squad-task handin|pass|fail NN --sha <sha>`, then send the text it prints to the names it prints; `handin NN --files` for a task with no commit, closed by the Manager with `merged NN` once it passed. A wrong sha is refused, and so is a `HANDIN` message with no commit. Role settings allow the commands. why: a document scope recorded three hand-ins on one unrelated commit.
- Watchdog: nudges end with `Next: <task> <what> (<who>)`; new switch `squad-watchdog dispatch on|log|off`, `log` by default. why: a Team Lead was nudged twice about tasks that waited on Chieu.
- `squad-process`, `squad-start`, `squad-watchdog` and `squad-label` write no `__pycache__` in `bin/`. The `squad-inbox` cache test now checks a private copy of `bin/`. why: files left by any squad tool or hook failed the suite.

Deploy (Chieu): stop a running `squad-board`; merge; run `/squad:squad-process-update` for each squad. Rollback: revert the merge.

## v49 — 2026-12-21

Plugin 0.12.6. Five fixes from the outside evaluation (`.scratch/squad-evaluation/`, tickets 01-05). A `PASS` naming a sha no hand-in has no longer counts; a nudge that failed to send is sent again; the Manager's `git merge` needs a sha `squad-merge-check` accepts; a respawn waits for a running subagent. Two of Chieu's answers to it: the team and the plan go ahead with a notice (ADR 0046), and plugin work cites a product failure (ADR 0047). Rules SIZE-1, SIZE-13, SIZE-22, MRG-2, ITER-1, ITER-9, ITER-17, ITER-19, START-3, START-19 and TEAM-7 changed.

changed:
- SIZE-1: the Team Lead row says always on the team (ADR 0030), never out. SIZE-13: a late "4 or more tasks" signal no longer adds a Team Lead. SIZE-22: Plan and task order belong to the Manager; Developer spawning, routine messages and 3 returns stay "Team Lead, then Manager". why: the three lines contradicted ADR 0030 and `who.md`.
- MRG-2: "every checker of the task passed the sha (`squad-merge-check` lists them)", in place of "both checkers"; a hook refuses a `git merge` that `squad-merge-check` does not accept, and in a goal the command takes a `SCOPE_DIR=<scope home>` prefix. why: a scope may have one QA or none (ADR 0036), and the merge was guarded by prose only.
- `squad-task`: a `PASS` naming a sha that no hand-in has is stored under that sha and does not count for the current hand-in; W5 now ends `; not counted`. A `FAIL` still lands on the current hand-in. `squad-ledger` (old scopes) does the same for a `PASS`. why: such a `PASS` passed the current sha, which the reviewer may never have seen.
- Watchdog: a 5 or 15 minute nudge whose send failed is due again on the next pass, at most 3 sends per mark in one idle spell (`given up after 3 failures` is logged once). why: a failed send kept its mark and the nudge never went out.
- New PreToolUse hook `squad-merge-gate` (Bash): for the Manager, `git merge` runs `squad-merge-check <target>` first and is denied on a refuse, and also when the check cannot run (no scope home, no target, a tool error). `--abort`, `--quit` and merges inside a linked worktree are never checked. Chieu's yes stays the rule (MRG-1).
- `squad-respawn` refuses (exit 1) while the agent's session has a subagent running: a foreground Agent call with no result, or a background one with no `<task-notification>` yet, written to in the last 30 minutes. `--force` skips it. The watchdog's cold-cache pass (`skipped: subagent running`) and the sleep notes phase skip such an agent. New `squadtranscript.subagent_running` and `squadtranscript.py subagent-running <session>`. why: a Developer's review subagent was killed by a respawn.
- ITER-19 (ADR 0046): the team and the plan, at the start or changed inside the brief and AC, are routine gates: they go ahead with `[info] <scope> team: <roles>; say undo` or `[info] <scope> plan: <what changed>; say undo`. Still asked: merge, push, deploy; a scope outside the agreed plan or a goal's split; a product, data or irreversible choice. Undo runs the reverse `squad-team` command, or restores the previous plan. ITER-1, ITER-17, SIZE-1, SIZE-13, START-3, START-19 and TEAM-7 follow. `squad-team add designer|architect` no longer needs `--po-ok` (still accepted). why: Chieu's answer 4; most stops were a yes he always gives.
- ITER-9 (ADR 0047): a Coach plugin proposal starts with `Seen in: <scope>: <signal>` naming a product scope; one without it goes under `## Backlog`. The project `CLAUDE.md` asks the same of new tickets here. why: Chieu's answer 5; 40% of spend went to the plugin itself.

Deploy (Chieu): merge; `claude plugin update` to 0.12.6; run `/squad:squad-process-update` for each squad so its pin and open homes carry the changed rules. Running sessions get the new hook at their next start. Rollback: revert the merge.

## v48 — 2026-12-16

Plugin 0.12.5. Three proposals from the versioning-review Coach (squad general), scope plugin-proposals. A checker's `PASS` and `FAIL` go to the Developer and the Team Lead by roster name; the watchdog stops nudging while the PO holds the next step; `squad-usage` and `squad-report` count agents whose roster row is gone. Rules REV-12, MSG-19, LC-17, LC-20b and NOTE-3 changed.

changed:
- REV-12: `PASS` and `FAIL` go to the Developer and to the Team Lead, each by its agent name in `roster.md`, same turn, same text; never a `uds:` socket. why: a `PASS` to a retired Developer failed and the Team Lead, not copied, never saw it.
- MSG-19: `HANDIN` goes to the checkers only; `PASS` and `FAIL` also reach the Team Lead. why: it still said the Team Lead was not copied on verdicts.
- LC-17: the Team Lead reads `PASS` and `FAIL` by name; `HANDIN` does not reach it. why: same.
- LC-20b: the Developer's `STATUS NN: passed <sha>` follows a `PASS` that was also sent to the Team Lead. why: same.
- NOTE-3 and the Team Lead role file (`agents/team-lead.md`): "not copied" applies to `HANDIN` only. why: same.
- `squad-log-message` resolves a `uds:` recipient to its roster name (the record keeps the address in `to_address`); when it cannot, the record keeps the address and the sender gets a hint naming the roster names to use. New `squad-whoami --address` and `squadsession.resolve_address` do it.
- `squad-ledger` counts a verdict sent to two recipients once: the same `returns` and one history entry, so the 3-returns notice of `squad-log-message` fires once.
- The W5 warning of `squad-task` (shown by `squad-log-message`) prints `expected <sha>, got <sha>`; with no hand-in recorded it says so.
- Watchdog (ADR 0037 amended): `00-*` files and numbered files with no `Status:` and no AC or Acceptance heading never wait; a ticket with `## AC` but no `Status:` still waits. The nudge, the blind note and the goal-home fallback are silent while the Manager's pane is `blocked`; the nudge is also silent while an unanswered escalation whose `Blocks:` names every waiting task is open (per scope in the fallback); one that holds only some tasks leaves it on. Each silence writes one log line per spell saying why. Cold-cache and blocked-pane passes are unchanged. why: 3 of 4 nudges in the Coach's scope named a design file or a passed task; two fell while the PO held the next step.
- `squad-usage` lists agents found in `spawn` rows of `usage-events.jsonl` with no roster row after the live rows, labelled `retired`; `--sessions NAME` works for them. `squad-report` counts their cost, role and sessions in the totals and in `agents_total`; `squad-report status` does not call a fresh report stale because of them. New `bin/squadtranscript.py` helper. A missing or corrupt `usage-events.jsonl` gives the old output. why: in the Coach's scope the report counted 3 agents and $4.59; 20 sessions were missing.

The general squad's overlay rule SQ-1 (`until: plugin-01`) can go: item 1 (REV-12 and the verdict recipients) landed in this version.

Deploy (Chieu): merge; `claude plugin update` to 0.12.5; run `/squad:squad-process-update` for each squad so its pin and open homes carry the changed rules; remove SQ-1 from the `general` squad overlay. Rollback: revert the merge.

## v47 — 2026-12-12

Plugin 0.12.4. No squad role has the advisor tool; a hard task gets one Opus High subagent instead (ADR 0045). Rules LC-25, LC-26, COST-11, ITER-17, SIZE-9a and WHO-2d changed; start-up text START-3b changed.

changed:
- LC-25: now "Second opinion": only for a task with 3 returns or one marked complex in its task file (an irreversible choice counts), one subagent with `model: opus`, `effort: high`, no fork, briefed from files, noted in the task file; the rule is the ask the Agent tool requires. The "2 failed tries" and "2 unanswered `BLOCKED`" triggers are removed. why: the PO wants a second opinion only at these points.
- LC-26: the Tech Lead, else the Manager, marks a complex task; an irreversible choice gets the LC-25 subagent; "Otherwise you decide when to consult it" is removed. why: same.
- COST-11: a failure or escalation no longer sends a role to the advisor. why: it is not one of the two triggers.
- ITER-17: away mode no longer says "advisor first". why: same.
- SIZE-9a: the Architect runs the LC-25 subagent before an irreversible recommendation. why: no role has the advisor tool.
- WHO-2d: the Manager recommends after the LC-25 subagent. why: same.
- START-3b: the team table shows model and effort only. why: same.
- `advisorModel` is `""` (off) in every settings template, Manager and Tech Lead included. why: the PO wants no advisor tool in the team.
- The third-return notice of `squad-log-message` tells the Developer to spawn the subagent.

Deploy (Chieu): merge; `claude plugin update` to 0.12.4; run `/squad:squad-process-update` for each squad, which moves its pin and open homes so their sessions get the new settings and rules. A squad overlay or a full settings file that sets `advisorModel` keeps the tool: remove that key.

## v46 — 2026-12-12

Plugin 0.12.3. One ticket file per task, in the scope's `tasks/` (ADR 0044); the advisor is on only for the Manager and the Tech Lead by default; the Architect runs on Opus; the Tech Lead and QA whitebox do not re-run a test the Developer's receipt covers. Rule LC-25 changed; start-up text START-3b changed.

changed:
- `advisorModel` in the settings templates is `""` (off) for Developer, QA whitebox, QA blackbox, Team Lead, BA, Designer, Architect and Process Coach; `opus` stays for Manager and Tech Lead. why: every session forwards its whole conversation to the advisor on each call; in one 4-ticket scope that was about 14 calls from roles that could not show what the calls gave.
- Architect default is Opus at high effort (before: Sonnet at high). why: the Architect makes the irreversible choices and no longer has an advisor to check them.
- The ticket is `$SCOPE_DIR/tasks/NN.md`, one copy, for every project; the plugin no longer reads or asks for `.scratch/<slug>/issues/` or a `tickets:` line. A project tracker (Jira) is a mirror the project's own rules keep. Rules FILE-3, FILE-7, FILE-9, FILE-11, EVID-0, EVID-1, EVID-2a to 2e, EVID-4, EVID-9e, MRG-2, REV-14a, START-3, the lifecycle line on keeping the Developer, and ITER-6c's evidence link changed; the `scope.md`, `ticket.md` and `project.md` templates lost the `.scratch` and `tickets:` text. why: the same ticket existed twice and drifted (combatfix `sq51`).
- Evidence is `$SCOPE_DIR/tasks/<id>/evidence.md`, not on the Developer's branch. The Developer ends with `STATUS <task>: evidence ready`; the Tech Lead or Team Lead runs `squad-evidence check <folder>`. There is no evidence sha and no evidence-only HANDIN. why: 4 of 11 HANDINs in combatfix were evidence only.
- The HANDIN gate runs `squad-evidence check` on the ticket's evidence folder, with no worktree, sha or `--base`. `squadtask.slug_of` is the scope folder name; `squadtickets` reads only the scope's `tasks/` and a plan table, and no longer merges Developer-branch copies. The board, files panel and review pack no longer list `.scratch`.
- `ticket.md` has `Duties:` and `Files:` lines and LC-16 tells the Team Lead to fill them. why: `squad-spawn --task` stopped on a ticket with no `Files:` line in 5 scopes.
- `squad-usage` footer says "respawn line (600k, the same for every session)". why: it said 180k while the column printed 600k.
- Test receipt: the Developer records the test run in `evidence.md` `## Tests` (sha, files, counts) (EVID-9). The Tech Lead (role file, TEAM-6) and QA whitebox (role file, REV-2 step 2) count a receipt that names the handed-in sha as run, and re-run only when it is missing, names another sha, or the diff reaches code its files skip. why: in combatfix the Tech Lead re-ran 96, 122 and 8 tests the Developer had run green on the same sha, taking the Editor token each time.
- LC-25: a role with no advisor sends an `ASK` as MSG-4b says at the same points instead of consulting one. why: the rule told the Developer to consult an advisor it no longer has.
- START-3b: the team table shows the advisor from the role's settings, and says the PO switches a role with `settings/<role>.local.json`. why: "read-only unless the advisor probe found an off value" no longer matched.
- The third-return notice of `squad-log-message` tells the Developer to consult its advisor, or with none to ASK as MSG-4b says.

To switch a role back on, a squad adds `{"advisorModel": "opus"}` to `settings/<role>.local.json`.

Deploy (Chieu): merge; `claude plugin update` to 0.12.3; re-pin squads (`squad-process homes --check`) so their templates carry the new settings and rules. A squad overlay that already sets `advisorModel` keeps it. `/squad:squad-process-update` flags the changed rules only where the squad overlays them.
A squad that kept tickets in `.scratch` (lastvil) must move them before its next session, or the board and the HANDIN gate find none:
1. Move each scope's tickets from `.scratch/<slug>/issues/NN-*.md` into `<squad>/scopes/<scope>/tasks/` (a ticket already there with the same number: keep the newer, delete the other); move each `NN-x/` evidence folder with its ticket.
2. Delete the `tickets:` line from each `scope.md`; rename `<squad>/task-events/<tickets slug>.jsonl` to `<scope name>.jsonl`.
3. In `project.md`, set the "Tasks / tickets" and "Evidence" rows to `$SCOPE_DIR/tasks/` and `$SCOPE_DIR/tasks/<id>/evidence.md`; keep a Jira mirror rule in the overlay.
Rollback: revert the merge and move the tickets back.

## v45 — 2026-12-12

Plugin 0.12.2. On native Windows the `bin/` commands start from PowerShell. No rule changes.

added:
- A `.cmd` launcher next to each command in `bin/` (hook scripts have none). why: `squad-start` typed in a PowerShell herdr tab opened the Windows "Open with" dialog, because the script has no extension.
- `bin/squadbash.py`: the launchers of the bash commands run them with Git's bash. why: a bare `bash` in PowerShell can be the WSL launcher.
- A test that fails when a command has no launcher. why: a new command would open the dialog again.

changed:
- ADR 0011 and the README: PowerShell is supported for starting commands; the scripts still run in Git Bash. why: the ADR said PowerShell was not a target.

Deploy (Chieu): merge. A folder marketplace reads the new version at the next session; any other install needs `claude plugin update`. No re-pin and no `/squad:squad-process-update` run is needed. Rollback: revert the merge.

## v44 — 2026-12-11

Plugin 0.12.1. Goal plugin-followups, scope team-switch: an account switch moves a squad team together, notes are saved before the computer sleeps, and a lazily respawned role is shown the messages it missed. No rule changes.

added:
- Team move in `tools/claude-accounts/bin/cautoswitch` (not Windows, and `CSWITCH_RESPAWN` not `off`): the members of a workspace are told who the team waits for, idle ones save notes and hold, busy ones finish the step first, then all get a go together (`squad-respawn`, or `--lazy` if idle or waiting). `CSWITCH_NOTES_WAIT` bounds an idle member that saves no notes. A blocked member gets one notification and the team keeps waiting. An old account at its limit falls back to resume. why: one agent moving alone could not reach teammates on the other account (each account has its own session list).
- Hold files `<home>/switch.hold` and `<home>/sleep.hold` (`bin/squadhold.py`): while one is active the watchdog does not prompt, nudge, respawn or restart a held agent, and `squad-spawn` exits 2 for a new agent (a respawn of an agent not named in the hold goes on). why: a team that waits looks idle and would have landed on the new account early.
- Notes before sleep: a due sleep in `squad-watchdog` first asks squad agents with a large context, in every squad on the machine, to save notes, lazily respawns each once saved, and suspends after 600 s at the latest (`SQUAD_WATCHDOG_SLEEP_NOTES_S`). A blocked or out-of-quota agent is skipped; sessions outside a squad are left alone. why: the suspend cooled the cache of every agent and some had no notes.
- A lazily respawned role is shown its missed messages: the first prompt lists up to 10 `messages.jsonl` records to it (the scope's and its goal's) logged since 300 s before its notes were saved, oldest first. why: a HANDIN logged seconds before the notes were written was not in them.
- `hooks/herdr-bg`: a waiting Monitor now shows as `⏵ 1 monitor` on the herdr pane. Its row gets an expiry (start + `timeout_ms`, 5 min if missing, 1 h if `persistent`) and is kept until then or until `TaskStop`. Known limit: a Monitor whose source ends early keeps the token until the expiry. why: a Monitor has no `.output` file, so `reconcile()` dropped the row and the watchdog saw the agent as idle.

changed:
- A pending cold-cache prompt is dropped when its session is gone or took new work (`watchdog.cold.json` keeps the roster `session`). why: a later write of the notes was read as the answer and the watchdog restarted a working agent.
- `squad-usage` and `read_session` take the context of an advisor turn from the last `message` pass. why: both passes were added, so the turn read twice its size.
- `squad-usage --set-session` locks `roster.md` (`<roster>.lock` directory) and replaces it atomically. why: two agents respawning at once could lose a session id.

Deploy (Chieu): merge; `claude plugin update` to 0.12.1; re-pin squads (`squad-process homes --check`). No `/squad:squad-process-update` run is needed. Live watchdogs keep the old code until they stop (`squad-watchdog stop`, then the next spawn starts one); never restart a running `cautoswitch` without checking it holds no move. The running `cautoswitch` is the Windows copy, which writes no hold file and needs Chieu's yes to update. Rollback: revert the merge.

## v43 — 2026-12-11

Plugin 0.12.0. Process skills: process text can reach a role as a Claude Code skill; the plugin ships the mechanism and no process skill yet. Token Coach is renamed Process Coach and now reviews the squad's rules and skills as well as its token spend.

added:
- Skill folders: `templates/squad/skills/` (the plugin set, pinned with the plugin) and `<squad>/skills/` (the squad's adds and overrides, live), one `sq-<name>/SKILL.md` each, targeted by `squad-roles` and `squad-when`. `squad-init` seeds `<squad>/skills/README.md`. why: a squad needs a place to add, override or drop process text without editing the plugin.
- `squad-process skills <role>`: builds the effective set, selects the role's skills and copies them to one folder; `--dry-run` only lists them with their listing bytes. why: one seam does selection and copy, and the listing bytes are what a moved rule costs.
- Rule header `skill: sq-<name>` (also in an overlay operation): the rule stays as the trigger and names the skill that holds its text. Only a rule that uses it changes its hash. why: a rule had no way to say which skill holds its text.
- Skill lint in `squad-process lint` (and `--squad-dir` for the squad folder): folder name, description at most 300 bytes, `squad-*` keys, duplicate names, stale, clash and orphan copies, and the pointers between rules and skills. why: Claude Code ignores unknown keys, so a typo delivered nothing and said nothing.
- `squad-process upgrade`: a Skills part. `--check` lists stale, clash and orphan squad copies, `--apply` takes `--resolve sq-<name>=<keep|take>` (`take` backs the copy up under `squad-backups/`), and `upstream` lists copies marked `squad-upstream: proposed`. why: a refused spawn needs a way back that the PO confirms.
- Wider Coach mandate: at the retro the Process Coach reviews how the squad's rules and skills worked and its token spend, and proposes to create, edit or remove them; it changes nothing itself. Removals come first (a rule-reading table), then a history check of refused and removed ideas; a plugin gap seen a 2nd time becomes a ticket draft; accepted proposals are capped at 3 net and 1,000 B per scope; a small scope gets a short form; a metric met during a plugin change reads "unproven". why: a retro role that only adds rules grows the process and never checks whether a rule worked.
- An overlay rule may end with `until: <ticket>` (a stopgap for a plugin gap); lint requires it to be the last attribute line and the composed rule drops it. why: a stopgap needs a recorded end.

changed:
- Role renamed: Token Coach is now Process Coach (`squad-spawn process-coach`). The old name `token-coach` still works through 0.12.x, with a notice, and is removed no earlier than 0.13.0. A spawn names the Coach as its plugin root knows it, so a squad pinned to an older plugin keeps `token-coach` (card, rules, settings, roster). why: the role now reviews the whole process, not only tokens.
- Squad files keep `token-coach` in overlay `roles:` and `aware:` lines and skill `squad-roles` lines through 0.12.x; `squad-process lint` warns when one names `process-coach`. A migration at 0.13.0 or later rewrites those lines before the alias goes. why: older pins read the same live files and know only the old name.
- `squad-process upgrade` copies `settings/token-coach.local.json` to `settings/process-coach.local.json` (`--check` lists it, `--apply --yes` copies and logs it, also when the pin is current) and rewrites no overlay or skill line. The old file stays for older pins. Through 0.12.x an edit to the Coach settings goes into both files (new pins read the new one, old pins the old one); with both present `process-coach.local.json` wins and nothing is written. why: a squad's Coach permissions must follow the rename without breaking an open scope on an old pin.
- The first prompt of a spawned or respawned role says "read no other rule file" (before: "read no other process file") and tells it to read the data files its rules or task name (scope, goal, plan, tickets, base failures, changelog). why: the old wording could be read as forbidding those files.
- `squad-spawn`, first prompt: a failed `agent start` with the agent found goes on and sends the prompt; with no agent it exits 1 and says the first prompt was not sent. An agent blocked on a dialog gets no typed prompt and no Enter (`started` false, a warning, a marker with `notyped`); `squad-watchdog` then tells the spawner to use `herdr agent read` and `herdr agent prompt`, never `send-keys`. why: a prompt could be lost without anyone knowing, or typed into a dialog.
- The skill name clash warning no longer says which copy wins: which one loads under the bare name is unknown until checked live. why: it stated something never checked.
- Rules CLOSE-1, CLOSE-4, FILE-11, ITER-6, 6b, 6c, 7 to 10, 13 to 15, 18, SAFE-5, SIZE-21a, SPAWN-2b, SPAWN-9, START-3, START-5 and START-17 changed (the rename and the mandate), so an overlay operation on one of them is flagged at the next upgrade. why: the operation was written against the old text.
- The resume sentence in the Manager rules (START line 1) is shorter: the pick list and `--list` are described in the README and the `squad-start` skill. why: the Manager rules stay within their byte bar.
- Spawn delivery: `squad-spawn` puts the role's skills into `roles/<agent>.skills/` and passes `--add-dir`, also with `SQUAD_SPAWN_USER_CONFIG=1` when at least one skill is delivered; respawn does the same. A name that also exists in the project's or user's skills is warned about. why: a spawned role loads skills only from folders it is given.
- `squad-spawn` refuses (exit 2) on a stale, clash or orphan squad copy, or one with bad frontmatter or unreadable files, before any worktree, label or herdr call. `squad-respawn` refuses the same way after its `herdr agent get`; it renames the live agent back, so the agent and its folder stay as they were. why: an outdated override would hand a role old process text.

No migration for skills: an existing squad without `<squad>/skills/` has no squad skills. A pin older than process skills delivers none.

Deploy (Chieu): merge; `claude plugin update` to 0.12.0; `squad-process homes --check` and re-pin squads; per squad `/squad:squad-process-update` (copies the Coach settings file, flags stale overlay operations); `squad-watchdog stop` for live watchdogs. Checks after: `squad-spawn process-coach x --scope <s> --dry-run` on one squad on the new pin and one on an old pin (the old one shows `token-coach` only once that pin's runtime is built; before that it shows `process-coach`). Rollback: revert the merge, `claude plugin update`, restore the overlay from `squad-backups/`, write the old `<version> <sha>` back into `<squad>/plugin.pin` (the upgrade's `process-log.md` row names it), then `squad-process homes --check` and `--apply` to move open homes back; `token-coach.local.json` is still there.

## v42 — unreleased

Plugin 0.11.10. Goal squads-ux: resume is easier to start, `/squads` opens faster and `/squad` lists the session's own squad. No rule changes.

added:
- `squad-start --resume --lazy` and a `Resume lazy` command in the `/squads` pane: the same resume, but the Manager starts with no prompt and costs no tokens until a message arrives. why: a resume always sent the RESPAWN prompt.
- Pick lists: `squad-start` with `--squad` missing, or `--resume` without a name, prints a numbered list (squad first, then goal or lone scope) and `--list` prints it and stops. The read is light: names, kind, last touched, open or done. why: a wrong or missing name used to end in an error text.
- `/squad` (`hooks/squads`): the `/squads` pane for the session's own squad (`SQUAD_DIR`'s last part, `squad-tree --json --squad <name>`, title `Squad: <name>`). A plain session gets one line (`/squad works in a squad session. /squads lists every squad.`) and no pane. `/squads` shows every squad again. why: a squad session needs its own board, not the whole repo.

changed:
- Manual resume starts the watchdog (`squad-start --resume`, plain or lazy, and the copied `Resume session` text), only when no watchdog of that home has a fresh heartbeat. An automatic respawn never starts one. why: a resumed home had no watchdog until the next spawn.
- `/squads` speed: one `squad-tree` run at session start (the first pane finds a tree), one `git ls-tree` batch for the ticket reads, a cell-width fast path for ASCII; `squad-tree --json` output is unchanged. why: the first open took over half a second on a large repo. No cache file is written (ADR 0026).
- `ui` state of the pane: new `squad` field, `shape` key `squads-ui-2` (an older stored state is declined).

Deploy (Chieu): merge; `claude plugin update` to 0.11.10; reload the plugin so `/squad` registers. No `/squad:squad-process-update` run is needed and no re-pin. Rollback: revert the merge.

## v40 — 2026-12-06

Plugin 0.11.9. The watchdog wakes a Team Lead whose tickets have no readable status; no rule changes.

changed:
- `squadtickets.status_of`: reads `Status:` (else `State:`) with optional markdown (`**Status:** ready`, `**Status**: ready`, `- Status: ready`, backticks around the value) and looks in the first 30 lines, not 12. why: the squad's ticket files use bold `**Status:**`, and one had it at line 22, so every status read as empty.
- `squad-watchdog`: a ticket waits when it has not passed (event store, a `passed`/`done`/`merged` status, or a `merged` event) and its status is open or unknown (empty), not only when it is a known open word. The 5 and 15 minute nudges and the `blind` line (once per spell) now follow for a scope with no readable status; the text says `no status`. why: scope baltune3 (game-balance) logged `blind` once on 2026-12-03 and never nudged; its Team Lead said "next: I spawn the Developer for ticket 06", ended its turn and sat idle for 7.7 h.
- `squad-watchdog` (goal home, ADR 0037 amended): after 20 idle minutes it sends ONE message per scope and spell to the Team Lead of each scope with a waiting ticket whose own watchdog sent no nudge since the spell began (the goal Manager when that Team Lead is absent or blocked). Log line `fallback 20 min to ...`. A goal that waits on Chieu with no waiting ticket is still never nudged; nothing goes into a `blocked` pane. why: the goal watchdog saw the 7.7 h idle spell and had to stay silent.

Deploy (Chieu): merge; `claude plugin update` to 0.11.9; re-pin squads (`squad-process homes --check`). No `/squad:squad-process-update` run is needed. Live watchdogs keep the old code until they stop (`squad-watchdog stop`, then the next spawn starts one). Rollback: revert the merge.

## v39 — 2026-11-29

Plugin 0.11.8. The watchdog's lazy respawn runs on Windows; no rule changes.

changed:
- `squad-watchdog` (cold-cache pass): `squad-respawn <name> --lazy` is run through Git for Windows' bash on Windows (`bash_argv`); other hosts are unchanged. A missing bash is logged as `respawn lazy failed ...: bash not found`. why: the script was run directly and failed with `[WinError 193] %1 is not a valid Win32 application`, so no idle session was ever respawned after its COLD CACHE notes (seen on the game-balance Manager in `Guardian - Learn`: prompted, notes written, never restarted).
- `squadio.herdr_bin()` (used by `squad-watchdog` and `squad-start` to run `herdr`): a `herdr.cmd`/`.bat` on PATH is run by its path, else the bare name as before. why: a bare name never finds a `.cmd` shim on Windows, so the tests' fake `herdr` could not be used and the watchdog tests called the real one. No change for a real `herdr.exe`.
- `squad-usage-hook` (Windows): the two `jq` reads drop the CR that `jq.exe` ends its lines with. why: the last field (the transcript path) was a lone CR, `squad-usage` failed on it, and the cost-rule notice (`fresh`, the 600k line) never fired on Windows.
- `squad-usage-hook`, `squad-respawn`, `squad-event`, `squad-log-message` (hosts without `flock`): the mkdir-lock wait is 5 s of wall clock (`SECONDS`), not 250 loops of `sleep 0.02`. why: a loop costs tens of ms on Windows, so the wait took minutes. No change on Linux and WSL, which have `flock`.
- `squad-start`: the workspace rename also runs `herdr` through `herdr_bin()`.

Deploy (Chieu): merge; `claude plugin update` to 0.11.8. No `/squad:squad-process-update` run is needed. Live watchdogs keep the old code until they stop (`squad-watchdog stop`, then the next spawn starts one). Rollback: revert the merge.

## v38 — 2026-11-29

Plugin 0.11.7. `squad-spawn` types a command a PowerShell pane can read; no rule changes.

changed:
- `squad-spawn` (the `agent_pane_busy` fallback that types the `claude` command into the pane with `herdr pane run`): every argument that is not plain is single-quoted, and an embedded quote is written for the pane's shell (`''` in PowerShell, `'\''` in bash). why: `printf %q` wrote `Guardian\ -\ Learn` and `project\,local`, which PowerShell does not read as escapes, so a repo path with a space split at the space and `claude` stopped with `Cannot use settings file (EISDIR ...)` (seen starting the game-balance Manager in `Guardian - Learn`).

Deploy (Chieu): merge; `claude plugin update` to 0.11.7; re-pin squads. No `/squad:squad-process-update` run is needed. Rollback: revert the merge.

## v37 — 2026-11-29

Plugin 0.11.6. The watchdog stops when its home has nobody left, and a goal home stops nudging; no rule changes.

changed:
- `squad-watchdog stop [--if-pod-gone] [--gone NAME] [--agent NAME]` and `squad-retire`: retiring the last agent of a home's roster stops that home's watchdog (its herdr tab closes); `squad-spawn` starts one again. Also stops after every agent of the own roster is gone for 30 min (`SQUAD_WATCHDOG_POD_GONE`). The Manager counts as an agent of its roster: while it lives its cold cache is served. Passed tickets and `done` goals never stop it (ADR 0028's "all goals done; watchdog stops" is dropped). why: the `watchdog` tab stayed open for good.
- `squad-watchdog run`: claims the home before its first pass, a second process leaves, a stop request during the wait between passes ends the loop; `ensure` treats a pending stop as "not alive"; the `tick` command keeps the running watchdog's beat and pid. why: two watchdogs for one home and a lost stop.
- Idle nudges (ADR 0037): a goal home sends none; a scope home still tells its Team Lead, else the Manager.

Deploy (Chieu): merge; `claude plugin update` to 0.11.6. No `/squad:squad-process-update` run is needed. Live watchdogs keep the old code until they stop. Rollback: revert the merge; a leftover `watchdog.stop` file is harmless (it names a pid and is removed by `run`).

## v36 — 2026-11-28

Plugin 0.11.5. The respawn line is a fixed 600k for every session (Chieu's call).

changed:
- COST-3, all roles; `bin/squad-usage` (`LINE`), the usage hook and the Manager guard: `fresh` fires at 600k context, the same for every session, and no longer at the context at first action + 50k (capped at 180k). A compaction still fires `fresh`. The `1st act` column stays as information. why: the watchdog now respawns idle sessions before their cache expires (COST-15), and a working session reads a warm cache, so an early respawn mostly cost the re-reading of rules, notes and context.
- `iterations.md`: the Token Coach tunes "the 600k respawn line" rather than "room and cap".

Deploy (Chieu): merge; `claude plugin update` to 0.11.5; run `/squad:squad-process-update` so the squads get the new COST-3 text. Live sessions keep the old line until they are respawned. Rollback: revert the merge.

## v35 — 2026-11-27

Plugin 0.11.4. A first prompt counts as sent only once it is in the agent's transcript; no rule changes.

changed:
- `squad-spawn`: started = the prompt's first line is in the new session's transcript (`squadtranscript.py prompt-seen`), not the agent `working`. With no transcript at all, `working` on 2 polls in a row still counts. The `.unsent` marker now holds the spawner, then the prompt's first line. why: a cross-session message or a notification makes the agent `working` while the briefing is only typed; 0.11.3 read that as started, sent no Enter and wrote no marker (seen in guardian-dev-settingsui-1; reproduced 10 of 10 times with real herdr and Claude).
- `squad-watchdog`: removes an `.unsent` marker when the prompt is in the transcript (or the agent is gone or retired), not when the agent is `working`; it still tells the spawner only while the agent is idle. A marker without a prompt line keeps the 0.11.3 rule.

Deploy (Chieu): merge; `claude plugin update` to 0.11.4; re-pin squads (guardian is waiting for it). No `/squad:squad-process-update` run is needed. Live sessions keep their runtime until respawned. Rollback: revert the merge.

## v34 — 2026-11-25

Plugin 0.11.3. The watchdog wakes the spawner of an agent that never started (spawn-prompt-unsent 02); no rule changes.

changed:
- `squad-watchdog`: for each `roles/<agent>.unsent` marker (written by `squad-spawn` when the first prompt stayed unsent) it removes the marker when the agent is working, gone or retired, does nothing while it is blocked, and after 2 minutes of idle/done sends one `herdr agent prompt` to the spawner (else the Team Lead, else the Manager) naming `herdr agent send-keys <agent> Enter`. It never sends Enter itself. why: a spawner that missed the stdout warning left the agent idle with its prompt typed.

Deploy (Chieu): merge; `claude plugin update` to 0.11.3. No `/squad:squad-process-update` run is needed. Rollback: revert the merge; stale `.unsent` markers are plain files and harmless.

## v33 — 2026-11-25

Plugin 0.11.2. Tooling fixes found in the po-clarity iterations; no rule changes.

changed:
- Usage hook (09): it also runs after a tool call (PostToolUse, throttled to one check per 64 KiB of transcript growth, stamp `roles/<agent>.usage-check`), and `squad-usage --check-detail` prints `none` plus the numbers when no rule fires. why: `fresh` ran only when a turn ended, so a long run of tool calls went 70k to 240k past the line with no notice.
- `squad-usage` (10): an agent whose roster session has no transcript (after a lazy respawn) is found again through its newest `spawn` event, and the table shows `max peak`. why: the designer row read "no transcript" and `peak ctx` hid a 331k session behind a 61k one.
- `squad-usage` (11): `--sessions NAME` shows `start`, `1st act` and `act turn` per session, and the table gets `act turn` after `1st act`. why: nothing showed how many turns a Developer read before its first edit, and the context at its start.
- Task ids (12): `squad-task`, `squad-log-message`, `squad-spawn --task` and `squad-task-prompt` accept `integration` and `promotion` and never a rule id; `--task` falls back to `tasks/<id>.md` and the `Aim:` line and reads `Files:` after ` · `. why: integration hand-ins were logged with no task and rule ids became task events.
- `squad-ledger` (13): `--task NN` lists every PASS and FAIL of the task (sha, sender, cause, criteria named), and `--json` adds `history` for it. why: with no QA the cause of each return was lost and the failing sha's verdicts vanished at the next HANDIN.
- `squad-evidence check --base` and `squad-merge-check` (14): any file under a ticket's evidence folder (`checks.md`, `pane-states.txt`, subfolders) counts as evidence, not only `evidence.md` and `img/`. why: Developers deleted `checks.md` to get past the check, and the two tools disagreed with the board's `_evidence_only`.
- `squad-task` checkers and `squad-merge-check` (15): when no QA row is live and `scope.md` has a decided `team:` with no `qa-white` or `qa-black`, the only checker slot is `evidence` (the HANDIN hook's evidence PASS counts), and `squad-merge-check` skips old rows keyed by a rule id such as `SQ-10`. why: it refused a passed branch because it wanted PASSes from the retired QAs and read a rule id as a ticket.

Deploy (Chieu): merge; `claude plugin update` to 0.11.2. No `/squad:squad-process-update` run is needed (no rule text changed). The new usage check is a hook entry: it takes effect in sessions started after the update. Rollback: revert the merge, plugin back one version; `history` in `squad-ledger --json` and the extra `squad-usage` columns are additive.

## v32 — 2026-11-25

Plugin 0.11.1. Scratch work in `/tmp` no longer prompts Chieu (the tmp-scratch tickets 01-05).

changed:
- `bin/squad-tmp` new; `squad-spawn` (01): each agent gets a scratch dir `/tmp/squad-<uid>/<agent>` (0700) as `TMPDIR` and `SQUAD_TMP`, and `CLAUDE_CODE_TMPDIR` pins Claude Code's own task dir where `herdr-bg` looks for it. A respawn keeps the dir. why: agents cleaned scratch with `rm`, and Claude Code's built-in dangerous-rm check blocked 45 of those in 10 days; no permission rule can allow it.
- `squad-retire`, `squad-close` (02): delete the agent's scratch dir (`squad-tmp clean`), a not-live agent's too. why: the agent no longer deletes it.
- SAFE-11, SAFE-11b (03), all roles: scratch goes in `$TMPDIR`; never `rm` scratch; any other `rm` runs alone on literal paths. why: the old rule still recommended `rm -rf "$D"`, which the check blocks.
- `squad-tmp rm <path>` (04), all ten role settings templates allow `Bash(squad-tmp:*)`: deletes paths strictly inside the caller's `$SQUAD_TMP`, a symlink as a link. why: a big clone sometimes has to go before retire. It passes the built-in check on purpose; it checks the path itself.
- `squad-spawn` lean settings (05): the user's `rtk hook` PreToolUse hook is not merged into a role. why: it rewrites a command after auto mode reviewed it, so auto mode gives no verdict and the call prompts (332 times in 10 days).

Deploy (Chieu): merge; `claude plugin update` to 0.11.1; `/squad:squad-process-update` for SAFE-11 and SAFE-11b. Running agents keep plain `/tmp` until their next spawn or respawn; a squad with `settings/<role>.local.json` overlays gets `Bash(squad-tmp:*)` from the template; a legacy squad with full `settings/<role>.json` copies needs it added by hand. Rollback: revert the merge, plugin back to 0.11.0; scratch dirs left under `/tmp/squad-<uid>` are plain files.

## v31 — 2026-11-24

Plugin 0.11.0. Chieu sees where an inbox item sits in the plan, and tickets say what they want in plain words (the po-clarity scope).

changed:
- Board (01): the Tasks panel lists every ticket of a scope, from the Developer branch, the scope branch, a draft or main, with its source tagged. why: a ticket that lived only on a branch was missing from the board.
- `squad-inbox add` (03): a title or body with a bare ID (a ticket or item number, no words beside it) is refused with exit 2 and the IDs listed; a code span, a fenced block, a link or a first use followed by a gloss passes. `docs/inbox-body-guide.md` says so. why: Chieu could not read items that name things only by number. **Breaking for other squads:** an `add` they scripted with a bare ID now exits 2 until they add the words.
- Plan panel (04): `bin/squadplan.py`, `GET /api/plan` and `panel_plan.js` show each task or scope with aim, estimate, step, what it waits on and time spent. START-19c new (Manager, Team Lead): `Aim:` (60 characters, no bare IDs) and `Estimate:` lines in the task file. why: the order of work had to be rebuilt from the tickets each time.
- Board Files panel (07): a ticket row has a Preview button that reads the ticket through `GET /api/file` and draws it: a `diagram` fence under a caption bar with its spacing kept, a `text` fence as is, and an image from the ticket's evidence folder. `GET /api/file?img=1&base=<evidence folder>` serves png, jpg and svg only, inside `base`; svg is `image/svg+xml` with CSP `sandbox`; a path outside `base`, a symlink out of it or another extension is refused. A row click still opens VS Code. ADR 0020 amended. why: `renderMd` had no caller on the page, so a ticket's picture could only be read in VS Code.
- Inbox plan line (05): `squad-inbox list --json` gives each item a `plan` field `{pos, step, aim, next}` (or `null`) from the same reader, for the first scope or task its `--blocks` names. The po-inbox pane draws it as one dim row under the title; the board's inbox panel draws it as a muted line. Nothing is written to `inbox.jsonl`; the contract stays version 1 (additive field). why: "erd13 passed: confirm close" did not say which part of the plan erd13 was.
- ITER-19 new; ITER-5, ITER-11, CLOSE-1, CLOSE-3b, GOAL-1, GOAL-6b, SUITE-1, 1b, 2d, 3, 3b (02): a routine gate (close a passed scope with 0 open findings, start the next scope in the agreed plan) goes ahead with one `read` `[info]` notice that says "undo"; the full-suite ask has no `--blocks` and blocks nothing. Repo `CLAUDE.md` "Running tests": the `--tz` ask is non-blocking. why: on guardian `clarify` 8 of 24 inbox items were a yes Chieu always gives.
- LC-9c new (Manager, Tech Lead, BA, Architect) and `templates/squad/ticket.md` new: a ticket opens with a picture chosen by the change, and its Problem is at most 3 sentences; Problem / Change / AC / Comments, with the plan lines `Aim:`, `Estimate:`, `Depends on:`. why: Chieu rebuilt the picture of long tickets in his head.

Deploy (Chieu): merge; `claude plugin update` to 0.11.0; `/squad:squad-process-update` for START-19c, LC-9c and ITER-19; restart `squad-board` (new image mode of `/api/file`), restart open po-inbox panes (`/inbox`) and reload the board to see the plan line. Every squad's Manager meets the new `squad-inbox add` refusal of a bare ID (exit 2, the message says how to fix it). Rollback: revert the merge, plugin back one version; a `plan` key in a snapshot is ignored by an older pane, and an older board ignores it too; the `add` refusal goes with the revert.

## v30 — 2026-11-24

Plugin 0.10.12. A HANDIN whose evidence check fails is refused before it is sent (ADR 0034).

changed:
- `bin/squad-handin-gate` and `hooks/hooks.json`: a PreToolUse hook on SendMessage runs `squad-evidence check` before every `HANDIN` (`--base` the code sha on an `evidence sha` one) and denies it on a failure; a check that cannot run lets it through. why: 13 of 119 returns were evidence-only, the code was fine.
- `bin/squadtask.py`: `evidence_check` takes `base`; new `handin_gate`. why: the gate and the no-QA W9 path share one check.
- EVID-0 new (reviewers): no `FAIL` for a failing evidence check. LC-27: the HANDIN gate is the one blocking gate. why: the gate makes those returns impossible; two reviewers returned the same finding twice.

Deploy (Chieu): merge; `claude plugin update` to 0.10.12; `/squad:squad-process-update` for EVID-0 and LC-27. Running agents get the hook at their next session start. Rollback: revert the merge, plugin back to 0.10.11.

## v29 — 2026-11-24

Plugin 0.10.11. Upstream proposals from the guardian, board and plugin squads become plugin rules (tickets 01-06).

changed:
- COST-16 (01): a Developer reads its usage row at each commit. why: it replaces the usage ops of board SQ-5 and plugin SQ-3c and SQ-3d.
- SUITE-7, 7b, 7c, 7d, 7e, 7f and a FILE-6 row (02): `$SQUAD_DIR/base-failures.md` lists tests that fail on their base sha; the suite owner keeps it. why: the same failing test was proven again in scope after scope (replaces plugin SQ-15, SQ-17).
- LC-20f, EVID-2b, EVID-2d, LC-20b (03): the Team Lead keeps the Developer until `squad-evidence check` exits 0. why: replaces plugin SQ-20 and the EVID-2d op.
- GOAL-6a/6d/6e/6f, MRG-6, MRG-6b (04): integration only for related branches; a merge after main moved compares files first. `bin/squadmergecheck.py` text points at them. why: replaces plugin SQ-6, SQ-6b, SQ-7, SQ-7b.
- LC-14, LC-28, START-18, SPAWN-9 (05): a task waits for an open PO ask; the pin check at start; both QAs spawn before the first Developer. why: replaces plugin SQ-1, SQ-8, SQ-21, SQ-22.
- SAFE-11, SAFE-11b (06), all roles: `rm` under `/tmp` takes a literal absolute path and runs alone. why: Claude Code's dangerous-rm check fires on `cd`, `&&`, `;`, globs and `$(...)`; replaces guardian SQ-35.
- REV-8, REV-8b (06): REV-8 is unchanged; new REV-8b: a UI business AC names its viewport width, the value or rule, and a fixed clock. why: replaces board SQ-8.
- NOTE-1 (06): `Pointers` holds at most 5 paths with a line range or section. why: replaces board SQ-9.
- `tests/test_dev_rules_size.py`: the Developer byte limit is the measured worst case over every team set, designer and architect sets too (6858 B, limit 6950 B). why: the test already failed on 224 design teams at v28.
- Hooks (11): `bin/squadsession.py` and `bin/squad-whoami` find the agent of a session id in `roster.md`. The eight hooks `squad-log-message`, `squad-usage-hook`, `squad-lazy-hook`, `squad-notify`, `squad-path-guard`, `squad-manager-guard`, `squad-merge-record` and `squad-away-hook` call it only when `SQUAD_NAME` or `SQUAD_DIR` is missing. why: herdr restores a pane with `claude --resume <id>`, which has no `SQUAD_*` variables, so those hooks did nothing for a resumed session.

Deploy (Chieu): merge; `claude plugin update` to 0.10.11; every squad runs `/squad:squad-process-update`, then `squad-process upgrade --check` and drops the overlay ops named above (guardian SQ-35, SQ-41; board SQ-5, SQ-8, SQ-9; plugin SQ-1, SQ-3c, SQ-3d, SQ-6, SQ-6b, SQ-7, SQ-7b, SQ-8, SQ-15, SQ-17, SQ-20, SQ-21, SQ-22, EVID-2d replace). Running scopes keep their pin. Rollback: revert the merge, plugin back one version; the overlay ops stay until dropped, so nothing breaks.

## v28 — 2026-11-24

Plugin 0.10.10. The watchdog restarts idle roles lazily before their 1h prompt cache goes cold (ADR 0033).

changed:
- `bin/squad-watchdog`: a cold-cache pass: at 55 min idle over 50k context it prompts the role for notes, then respawns it. why: a **Cold cache** costs 2x on the next turn; no role watched the clock.
- `bin/squad-respawn --lazy`, `bin/squad-spawn --lazy`: a **Lazy respawn** starts the session and sends no prompt. why: the restart must not wake the role.
- `bin/squad-lazy-hook` and `hooks/hooks.json`: the first message after a lazy respawn gets "read your notes". why: the new session has no prompt telling it to.
- COST-8b rewritten, COST-15 new. why: the Manager acts before the PO wait passes the hour, and every role knows the watchdog will prompt it.
- ADR 0033 and the glossary (**Lazy respawn**, **Cold cache**, idle of a Home versus of one agent). why: the watchdog restarting a Manager or Team Lead is an exception to 0032.

Deploy (Chieu): merge; `claude plugin update` to 0.10.10; restart the watchdog (stale heartbeat, or close its tab); agents pick up the hook at their next respawn; `/squad:squad-process-update` for the rule change. Rollback: revert the merge, plugin back to 0.10.9 (leftover `roles/*.lazy` and `watchdog.cold.json` are inert).

## v27 — 2026-11-22

Plugin 0.10.8. `/squads`: a "Resume session" command (`claude --resume` of the Manager's own session), lists newest touched first, and local date and time in the detail screen.

changed:
- `bin/squadcommands.py`: new `resume-session` record next to `resume` (kept). why: Chieu wants to resume the Manager's own session, with its env vars, not start a new one.
- `bin/squadtree.py`: `touched` per goal and scope; goals, scopes, done goals and done scopes sort by it, newest first. why: Chieu wants the lists sorted by last touched.
- `hooks/squads`: the detail screen shows `Last`, `Touched` and `Closed` as local date and time with the offset; rows show the local date. why: UTC dates read a day off at +07.

Deploy (Chieu): merge; `claude plugin update` to 0.10.8; reload the mod. No process files change. Rollback: revert the merge, plugin back to 0.10.7.

## v26 — 2026-11-22

Plugin 0.10.7. A PO inbox item that has only a date shows its age in Chieu's local days (`today`, `1d`), not hours since midnight UTC.

changed:
- `hooks/po-inbox` `ageOf`: a day-precision `created` counts local calendar days; list, header and Details show `today` without "ago". why: a row dated today read `12h ago` in the evening at +07, and `now` before 07:00.

Deploy (Chieu): merge; `claude plugin update` to 0.10.7; reload the mod. No process files change. Rollback: revert the merge, plugin back to 0.10.6.

## v25 — 2026-11-22

Plugin 0.10.6. Every role works anywhere under `/tmp`, not only in `mktemp -d` dirs.

changed:
- All ten role settings templates: `permissions.additionalDirectories: ["/tmp"]`; allow `Read`, `Edit`, `Write` on `//tmp/**`; the `rm`/`rmdir` allows go from `/tmp/tmp.*` to `/tmp/*` and now reach every role, not six. why: the `tmp.` prefix prompted Chieu for ordinary scratch work.
- SAFE-11: scratch goes anywhere under `/tmp`; still one path per `rm` and `cd` out first. why: matches the new allows.

Deploy (Chieu): merge; `claude plugin update` to 0.10.6; then `/squad:squad-process-update` and respawn agents so their settings are rebuilt. Rollback: revert the merge, plugin back to 0.10.5.

## v24 — 2026-11-22

Plugin 0.10.5. The Team Lead spawns, respawns and retires every pod role on `team:` and the Developers; the Manager spawns only the Team Lead and, at the close, the Token Coach (ADR 0032).

changed:
- Rule text: SPAWN-2b, 2c, 4, 4a, 8b, 9, 10b, COST-10b, START-2c, START-5, SIZE-6b, SIZE-13, SIZE-21a, FILE-5b, 5c, MSG-5, MSG-6, `goal.md` and the `who.md` spawning row name the Team Lead as the spawner of the pod. why: COST-10b already told the Team Lead to respawn pod roles while SPAWN-9 forbade it.
- `roles:` of SPAWN-3, 4, 4a and START-4a add `team-lead`; SIZE-21a adds `aware: team-lead`. No rule ID is removed or renamed. why: a rule belongs to the role that acts on it.

Deploy (Chieu): merge; `claude plugin update` to 0.10.5; then `/squad:squad-process-update` so the squad upgrade and `squad-process homes --apply --yes` move each open home's pin and respawn its agents. A home pinned at 0.10.4 or older keeps the old Team Lead guard in its agents' `PATH`; a bare respawn changes nothing. Rollback: revert the merge, plugin back to 0.10.4, move the pins back by the same step.

## v23 — 2026-11-22

Plugin 0.10.4. A blocked goal gets no idle nudge, and a home's watchdog starts with its team.

changed:
- The idle test counts only `in progress` goals; all open goals `blocked`: one log line, no nudge, the watchdog keeps running. why: a goal waiting on Chieu has nothing the squad can do.
- `squad-start` starts no watchdog; the first non-Manager `squad-spawn` into a home does (a scope in a goal also starts the goal's), and `squad-watchdog sleep on` does when it is not running. START-19b no longer tells the Manager to run `ensure`. why: a lone Manager was nudged.

Deploy (Chieu): merge; `claude plugin update` to 0.10.4. Rollback: revert the merge, plugin back to 0.10.3.

## v22 — 2026-11-22

Plugin 0.10.3. The scope watchdog's Team Lead nudge asks for the goal status.

changed:
- With rows in `goals.md` and no open ticket, the Team Lead nudge (5 and 15 min) names each open goal and asks the Team Lead to send the Manager one line: done when all its tickets passed, else blocked with the reason. The Manager writes `goals.md`. why: after every ticket passed the goal stayed `in progress` and the watchdog never stopped.

Deploy (Chieu): merge; `claude plugin update` to 0.10.3. Rollback: revert the merge, plugin back to 0.10.2.

## v21 — 2026-11-21

Plugin 0.10.2. `squad-process upgrade` and `homes` find the newest plugin from a pinned session, and the upgrade skill moves the Manager's own goal or scope.

added:
- `squad-process homes --check|--apply [--yes] [--no-respawn] [--only NAME ...]`: lists the open homes' pins and moves chosen ones to the squad's `plugin.pin` when they compose there, one log row per home. why: open scopes kept the old pin until the next scope.
- The respawn stage: `homes --apply --yes` asks each moved home's live agents to save notes and respawns them at once; exit 4 when one stays `pending`.
- Pinned-session discovery (ticket 05): from a Manager session pinned at 0.10.2 or later, `upgrade` and `homes` find the newest plugin (repo checkout, else installed cache) and run it; none found, or an older one, exits 1 and names what was searched.
- Skill `squad-process-update`: a Home step after the squad upgrade (one inbox item: move all, only the goal, or leave) and a last step, the Manager's own respawn.

changed:
- `upgrade --check` exit 0 now still goes through `--apply`, so `plugin.pin` moves when nothing is flagged. why: the pin stayed old while the plugin moved on.
- `upgrade --apply --yes` logs "open scopes and goals keep their own pin until squad-process homes moves them" instead of the old claim that scopes in progress hold their scope.md pin; the skill's refused-home case moves the homes that compose with `--only`. why: both read wrong next to the new Home step.

Deploy (Chieu): merge; `claude plugin update` to 0.10.2. A session pinned at 0.10.0 or 0.10.1 has no discovery and the old skill: move it to 0.10.2 by hand first (there is no bootstrap for older pins). Rollback: revert the merge, plugin back to 0.10.1.

## v20 — 2026-11-21

Plugin 0.10.0. The Team Lead is always on the team and the Manager owns the plan (ADR 0030). Breaking for rule retargets and `when:` keys; Chieu deploys.

added:
- ADR 0030: the Team Lead is always on the team; the Manager owns the plan and settles disputes; the Team Lead coordinates (spawns and retires Developers, assigns per the plan, health checks, fixed escalation triggers) and never reorders the plan. why: every rule needed a Manager and a Team Lead variant.
- SPAWN-12: the Manager's subagent defaults (`model: sonnet`, `effort: high`; a fork is allowed). why: one place states them.
- `squad-process upgrade --check` lists overlay ops that name a removed rule or an old `when:` key, with the translation. why: overlays of other teams may go stale.
- `squad-team add|remove team-lead` refuses ("always on the team"). why: the role cannot be dropped.

changed:
- Watchdog (06): a scope's watchdog wakes its own Team Lead and falls back to the Manager while no Team Lead is up or when it is blocked; a scope inside a goal gets its own watchdog. why: ADR 0028 woke the Manager for pod matters.
- Defaults (05): Manager `opus medium`, Team Lead `sonnet low`.
- LC-7b, LC-15, LC-16, LC-17, MSG-6 and the rows of WHO: plan and assignment owners are the Manager and the Team Lead; the "plan owner" wording is gone. why: one reading for every team.
- `agents/team-lead.md`, `agents/manager.md`, README, CONTEXT.md: match the new roles.
- `team:` may still list `team-lead`: the engine accepts the token and ignores it.

removed:
- The 31 Manager-twin rules (tombstones in `_removed.md`, `replaced_by` named): COST-5a 6a 10a 13a 14a, FILE-5a, ITER-3b, LC-2b 5b 6b 7a 11b 11c 17b 22c, MSG-4a 7a 8a 11a 18, PROMO-5b, SIZE-6a 6c, SPAWN-2a 5a 8a 10a, START-2a, WHO-1a 3a 8a; also LC-20a, REV-1, REV-13a, ITER-6a. why: each was the variant for a scope without a Team Lead.
- The `plan-owner` duty and the `when:` keys `plan-owner` and `team-lead`: the engine rejects them; `lint` names `file:line`. why: they only chose between the variants.

Deploy (Chieu): merge the integration branch; `claude plugin update` to 0.10.0; check `squad-process lint`, `squad-process compose manager --home <a scope>` (Team Lead rules, no `plan-owner=` in `duties:`), `squad-process upgrade --check --squad-dir <each squad>`. Live roles pick up the rules at their next respawn; pinned scopes keep their runtime. Rollback: revert the merge, plugin back to 0.9.6.

## v19 — 2026-11-21

Plugin 0.9.6. The watchdog counts an agent with a herdr background-shell token as working for up to `SQUAD_WATCHDOG_BG_MAX` minutes (default 60); the plugin ships the `herdr-bg` hook.

added:
- `hooks/herdr-bg`: reports an agent's background shells to herdr as `tokens.bg`. why: herdr calls an agent that waits for a background test run idle.
- `SQUAD_WATCHDOG_BG_MAX`: minutes a bg token counts as working (60; `0` = off); `watchdog.log` says `bg busy:` and `bg cap:`.

changed:
- `squad-watchdog`: such an agent starts no idle spell, gets no nudge, holds the PC sleep and the "all goals done" stop until the cap. why: a full suite run looked like idle.

## v18 — 2026-11-20

Plugin 0.9.5. The watchdog follows a goals file and no longer wakes the Manager when a ticket passes; the rules say who writes the file and how a pass is told. A pinned squad keeps its own runtime until it re-pins. LC-20a, LC-20b, LC-20e and MSG-6 change hash, so `squad-process upgrade --check` names an overlay that replaced one.

added:
- START-19b: the Manager alone writes `goals.md` (add a row on each PO request, `done` when its tasks passed, `blocked` + inbox item when the PO must act) and runs `squad-watchdog ensure`. why: the watchdog reads this file.
- FILE-6: a `goals.md` row.
- ADR 0028: the watchdog follows the goals file (supersedes the wake text of ADR 0022).

changed:
- LC-20a, LC-20b, LC-20e: the Developer tells the plan owner `STATUS NN: passed <sha>`. why: the rules named no message type.
- MSG-6: the Team Lead tells the Manager one line when a goal is done or blocked, never a pass per ticket.
- START-19: both Managers write the first goal row from the brief.
- `agents/team-lead.md`: the context line matches MSG-19 (not copied on HANDIN, PASS, FAIL). why: the two contradicted.

## v17 — 2026-11-19

Plugin 0.9.4. Git risk actions (push, rebase, reset --hard, branch -D, checkout main/dev, merge into the PO's branch) raise Claude Code's confirm prompt instead of being denied; the rules say who may start them. A pinned squad keeps its own runtime until it re-pins; `squad-process upgrade --check` names an overlay that replaced one of these rules.

added:
none

changed:
- SAFE-1a: a Developer runs a git risk action only when the PO asked in its own session and it answered the confirm prompt. why: the settings now ask instead of deny.
- SAFE-1b: same for the Manager; deploy stays never. why: same.
- SAFE-5: a role may commit on the PO's branch when the PO asks. why: checkout main/dev is now possible.
- MRG-3: the Manager uses `--force`, `rebase`, `reset --hard` or `push` only as SAFE-1b allows. why: same.
- WHO-5: Push is split from deploy: the PO asks, the asked role runs it after the confirm prompt. why: same.
- Role settings ask instead of deny for these git actions.

## v16 — 2026-11-12

Plugin 0.9.2. The Squads pane takes three colours from the theme; nothing breaks and no rule changes. A pinned squad keeps its own runtime until it re-pins.

added:
- Every second row of the Squads list has the theme's `bashMessageBackgroundColor`; the row under the mouse has `userMessageBackgroundHover` (theme keys only).

changed:
- Command text in the Squads detail uses the theme key `ide` instead of `permission`.

## v15 — 2026-11-12

Plugin 0.9.1. The Squads pane now draws in colour; nothing breaks and no rule changes. A pinned squad keeps its own runtime until it re-pins.

added:
- Colours and styles in the Squads pane (theme keys only): needs you and stuck in bold, working, done and closed each in their own tone, command text in the accent, the change word and "Not yet" in a tone.
- `hooks/squads/pane-text --styles`: prints each run's style next to its text.

changed:
none

## v14 — 2026-11-12

Plugin 0.9.0. A new read-only Squads pane and `squad-tree`; no rule changes and nothing breaks. A pinned squad keeps its own runtime until it re-pins.

added:
- `squad-tree` (with `--json`): lists every squad home with its goals, scopes, next step and commands. Read-only.
- The Squads pane (`/squads`), a mod that draws the `squad-tree` output. It runs no command and writes nothing.
- ADR 0026: the Squads pane lists every home (amends 0007 and 0020).

changed:
none

## v13 — 2026-11-12

Plugin 0.8.1. Wording only; nothing breaks. A pinned squad keeps its own runtime until it re-pins. COST-3 and COST-8b change hash, so `squad-process upgrade --check` names an overlay that replaced one.

added:
none

changed:
- COST-3: it also carries the cost-hook trigger ("never a percent", a Stop-hook cost message) and says "a new ticket or PO wait makes old context useless" instead of "on a new task". why: COST-1 said the same, and "new task" was unclear for a role with one session per scope
- COST-8b: after a PO wait over 1h, respawn at the next quiet point, not at any context length. why: COST-8 and COST-3 already say when to respawn; the old text contradicted them
- NOTE-3: points at [COST-3]. why: COST-1 is gone
- The Developer text of the Stop hook (`bin/squad-usage-hook`) says "tell your plan owner" (the Team Lead when `team:` lists `team-lead`, else the Manager; [COST-5] or [COST-5a]). why: the Manager plans some scopes, and the text always named the Team Lead

removed:
- COST-1: merged into COST-3. why: two rules said "write notes, then respawn"
- COST-9: why: being over the respawn line already fires COST-3, so the idle case added nothing

retargeted:
none

## v12 — 2026-11-11

Plugin 0.8.0. New tools and rules; nothing breaks. A pinned squad keeps its own runtime until it re-pins; the 8 phase rules change hash, so `squad-process upgrade --check` names an overlay that replaced one.

added:
- COST-8b: the Manager respawns before its next spawn or reply after a PO wait longer than the cache lifetime. why: a cold cache costs more than a fresh session
- LC-6c: the plan owner may bundle 2-3 small tickets into one Developer session. why: one session per tiny ticket costs a fresh start each
- ITER-18: a rule added to an overlay names its metric and baseline; the Coach reads it at close. why: a rule that moves no number gets removed
- EVID-9, EVID-9b, EVID-9c, EVID-9d, EVID-9e: the check table (`evidence/<NN>/checks.md`) and who assembles evidence when `tech-ac = dev` and a QA blackbox is on the team. why: one table replaces the SQ-2 trace and QAs cannot write to the Developer's worktree

changed:
- LC-1, SIZE-16, SIZE-17c, START-1, START-19, TEAM-7, SPAWN-8a, SPAWN-8b, GOAL-3b, GOAL-3c, COST-8: "done" means merged; where a rule meant checked-and-passed it says "passed". why: done and passed were mixed
- EVID-3a, REV-9, SIZE-8b, SIZE-17d, START-13, ITER-3b, EVID-2b, EVID-2d, EVID-2e, REV-14a: the Manager's confirmation is the verdict, shots are a starting point for QA blackbox, the PO decides each irreversible choice, the `when:` keys match. why: rules contradicted each other
- MRG-2, MRG-3, MRG-4, MRG-5, CLOSE-2, CLOSE-4, CLOSE-5, ITER-6c: tagged `phase:`; the tool that starts the phase prints them and they are no longer attached to the Manager. why: the Manager's start-up fell from 779 to 566 lines

removed:
none

retargeted:
none

The overlay rule SQ-2 (AC trace) is replaced by the check-table rules (EVID-9 to EVID-9e); the Manager removes SQ-2 from `process.local.md` after the re-pin (WHO-6).

## v11 — 2026-11-04

Plugin 0.6.0 stays. Rule text only; no settings change.

added:
none

changed:
- ITER-4: new bullet: `squad-inbox park|unpark|resolve` and never waiting on a parked question. why: a parked question clears "Needs you" without answering it
- START-18: the Manager also reads `open-questions.md` of its level when present. why: the Manager must see parked questions
- START-19: the Manager writes `tickets: <feature-slug>` into `scope.md` at plan. why: the board reads the ticket folder from it

removed:
none

retargeted:
none

## v10 — 2026-10-28

Plugin 0.6.0 stays. Rule text only; no settings change.

added:
none

changed:
- ITER-4: new bullet: before the first `squad-inbox add` in a session, read the file `squad-inbox guide` prints. why: the Manager card no longer carries the inbox body guide pointer
- SAFE-11: scratch dirs: `mktemp -d`, one literal path per `rm`, none of `$`, backtick or `..`; an `rm /tmp/tmp.X` with a 2nd path, `$`, backtick or `..` after the prefix hits the settings ask globs and prompts the PO. why: scratch cleanup must not prompt the PO

removed:
none

retargeted:
none

## v9 — 2026-10-28

Plugin 0.6.0, breaking. Teams replace sizes (drop-scope-size, ADR 0018): `scope.md` carries one `team:` line, rules target the team through presence and duty facts, `size`, `qa-b` and the old `design:`, `architecture:` lines are rejected with a pointer to `squad-process adopt`. Overlay operations on retargeted rules go stale: run `squad-process upgrade`.

added:
- TEAM-1: Done when QA whitebox is the only QA (`qa-white = yes and qa-black = no`)
- TEAM-2: Done when QA blackbox is the only QA
- TEAM-3: Done with no QA on the team: the Developer's evidence confirmed by the code-check owner
- TEAM-4: QA whitebox checks the Developer's `## Behaviour` when no QA blackbox is on the team
- TEAM-5: the BA owns the business AC alone when no QA blackbox is on the team
- TEAM-6: the Tech Lead confirms the Developer's `## Review` when no QA whitebox is on the team
- TEAM-7: removing a role (iteration boundary, PO's OK, Handover names the new owner); runs `squad-team remove`
- WHO-1c: business scope, business AC and business doubt owned by the BA (`business-ac = ba`); the BA part of the old WHO-1b
- WHO-1d: business AC are the ticket and the Manager adds the BA on a doubt (`business-ac = ticket`); the Manager part of the old WHO-1a
- WHO-1e: the Team Lead owns plan, order and assignment (`plan-owner = team-lead`); the plan row of the old WHO-1b
- WHO-2f: the Developer owns `promote.md` (`promote-owner = dev`); the Developer half of the old WHO-2b
- REV-1b: the Team Lead confirms a hand-in when no QA is on the team and the Team Lead takes it (`handin-target = team-lead`)
- REV-13c: Developer hands in to the Team Lead when no QA is on the team
- REV-13d: Developer hands in to QA blackbox alone (`qa-white = no and qa-black = yes`)
- LC-20e: Developer is done when the Team Lead sent PASS, told to the Team Lead (`handin-target = team-lead`; no QA on the team)
- LC-11e: the Tech Lead designs inside `architecture.md`; split from LC-11d so no absent role acts
- EVID-8: `qa-b.md` is the only reviewer file when QA blackbox is the only QA
- SUITE-2f: QA blackbox on a team whose `suite-owner = dev` had no suites rule (SUITE-2d reaches only the Developer); runs touched test files, the Developer owns the full suite
- COST-4c: `when: tech-lead = yes`; a Tech Lead on a team with no Team Lead had no respawn rule (COST-4b needs the Team Lead); respawn once design and AC are in files. With a Team Lead the Tech Lead gets both COST-4b and COST-4c, accepted (one `when:` primary key only)

changed:
- SIZE-1: now the team proposal table (a row for every role), signals and risk flags; was the size proposal. Body rewritten, ID kept because starting.md cites it
- SIZE-2: now Done = every checker, both QAs variant (`qa-white = yes and qa-black = yes`); was the table of three sizes. ID kept: starting, lifecycle and spawning cite it
- SIZE-5a: business AC are the ticket when `business-ac = ticket`; the move-to-L sentence is now add the BA
- SIZE-5c: acts for QA blackbox only (`business-ac = ticket and qa-black = yes`); the Manager part moved to SIZE-5a so no absent role acts
- SIZE-6c: one Developer-duties rule for `plan-owner = manager`, copying the `duties:` header line; was the S variant of two twins
- SIZE-11a: when `doubt-owner = manager`; the scope moves to L is now add the BA
- SIZE-13: now adding a role by late signal; was moving a scope up a size. ID kept: review.md and who.md cite it; runs `squad-team add`
- SIZE-14: now a late signal found while building, add the role; was a behaviour change in S. ID kept: messages.md cites it
- SIZE-16: Handover on adding a role; wording only, no size
- SIZE-17a: joining a scope already under way; composes only with its own role on the team (`<role> = yes`), wording without size
- SIZE-17b: joining a scope already under way; composes only with its own role on the team (`<role> = yes`), wording without size
- SIZE-17c: joining a scope already under way; composes only with its own role on the team (`<role> = yes`), wording without size
- SIZE-17d: joining a scope already under way; composes only with its own role on the team (`<role> = yes`), wording without size
- SIZE-17e: joining a scope already under way; composes only with its own role on the team (`<role> = yes`), wording without size
- SIZE-23c: QA whitebox checks the diff against `architecture.md` whenever it is on the team (`qa-white = yes and architecture = yes`); adds it to the AC when it owns it
- SIZE-23d: acts for the Tech Lead only (`tech-ac = tech-lead and architecture = yes`); QA whitebox's check moved to SIZE-23c so no absent role acts
- SIZE-18: extra hands when `plan-owner = team-lead`
- SIZE-21a: now spawning the confirmed team (every team); was spawn without QA blackbox at M. ID kept: history snapshots cite it
- SIZE-22: now the duty owner chain table by team; was the table by size. ID kept: promotion.md cites it
- SIZE-9: dropped the words in every size; the duty is unchanged
- SIZE-9a: dropped the words in every size; the duty is unchanged
- SIZE-10a: wording only, no size
- SIZE-10b: wording only, no size
- SIZE-11b: the BA tells the plan owner instead of the Team Lead, so no absent role is named
- WHO-1a: now the plan owner row for a Manager who plans; business AC, task done and doubt rows moved to WHO-1b, WHO-1d
- WHO-1b: now the task-done row for every team (every checker, else the Manager confirms); was the owner table of an L scope
- WHO-2d: when `tech-lead = no`, QA whitebox agrees the technical AC when on the team; was S and M
- WHO-2e: wording only, the design notes line no longer says S, M, L
- WHO-2b: now the QA whitebox as promotion owner (`promote-owner = qa-white`); the Developer half moved to WHO-2f
- WHO-2c: promotion owner Tech Lead, the BA when on the team; was Tech Lead and BA at L
- WHO-3a: the team replaces the scope size in the process row
- WHO-3b: the team replaces the scope size in the process row
- START-1: the team's Done rule, not the size's
- START-3: the Manager proposes the team, not a size
- START-3b: the team table lists the roles of the proposed team
- START-19: first move is proposing the team, not sizing; was "First move: size and plan"
- FILE-6: `team:` in `scope.md`; promote.md and roster owners by duty, not by size
- FILE-7: plan owner and design notes by duty, not by size
- FILE-10: goal files owned by the risk owner (Tech Lead, else Manager), not by size
- GOAL-3a: the contract is agreed with the other scope's Tech Lead or, without one, its Manager
- GOAL-3c: when `tech-lead = no`, the Manager writes the contract; the Review check applies when no QA whitebox is on the team
- GOAL-6b: citation adds WHO-2f
- PROMO-3a: the BA hands lasting business rules to the owner of `promote.md`, not only the Tech Lead
- PROMO-3b: when `promote-owner = dev`; the BA's rules are checked too when a BA is on the team
- PROMO-5b: QA whitebox checks the promotion when on the team
- CLOSE-1: closing waits for every checker on the team, not both checkers
- ITER-1: the PO confirms the team; the roles on the team talk, not "by size"
- ITER-3b: the Manager writes the pod summary when it owns the plan and a QA is on the team (`handin-target = qas`); was M
- ITER-6: the Coach prompt names the team, not the size
- ITER-6a: Coach on request when no QA and no Team Lead (`handin-target = manager`); was S
- ITER-6b: Coach at every close with a QA or Team Lead; was M and L
- LC-2: `plan-owner = team-lead and design = yes`; acts for the Team Lead, the Tech Lead is aware (was L and design)
- LC-5: base on the last sha that passed the code check, only with QA blackbox (`plan-owner = team-lead and qa-black = yes`); no QA whitebox named
- LC-5b: same for `plan-owner = manager and qa-black = yes`
- LC-7a: Manager three-returns rule for `plan-owner = manager`; with QAs on the team the 3rd failing QA sends BLOCKED, and the Manager's own 3rd FAIL counts; merges the S and M twins. ID kept: squad-log-message cites it
- LC-7c: now the QA side: the 3rd failing QA sends the plan owner BLOCKED; was the Manager M variant. ID kept: squad-log-message and suites.md cite it
- LC-11d: Team Lead only (`plan-owner = team-lead and architecture = yes`); the Tech Lead part is LC-11e
- LC-14: `plan-owner = team-lead`; names the Team Lead only when it owns the plan
- LC-15: dropped the words naming the Tech Lead, so no absent role is named
- LC-16: deploy order is the one in the task or decisions file ([LC-13]); no Tech Lead named
- LC-20a: Done for the Developer when the Manager sent PASS, told to the Manager (`handin-target = manager`); was S
- LC-20b: Done when every checker sent PASS, told to the plan owner (`handin-target = qas`); was L with QA blackbox, now also M
- LC-22b: follow-ups batched by the Team Lead (`plan-owner = team-lead and qa = light`); was the Tech Lead at L
- REV-1: Manager confirmation when `handin-target = manager`; was S
- REV-14a: after a PASS a later commit goes to the same checkers handed in to; with QAs on the team the plan owner hears when every checker passes it; merges the S, M and L diff-check twins
- REV-19b: hand in to QA whitebox alone (`qa-white = yes and qa-black = no`); the done and Team Lead copy parts moved to LC-20a, LC-20b
- REV-21: the BA alone writes the business AC (`business-ac = ba and qa-black = no`); tells the owner of the behaviour check, no QA whitebox named
- REV-21b: cites [SIZE-5a] (the ticket as written) instead of [SIZE-5c]; `business-ac = ticket and qa-black = no`
- EVID-3a: review record when `handin-target = manager`; was S
- EVID-3b: both reviewer files (`qa-white = yes and qa-black = yes`); no size words
- REV-3b: final sha is the latest HANDIN unless [REV-3] names another (`handin-target = qas`); no Manager awareness, so S Managers (no QA) carry nothing
- MSG-6: `plan-owner = team-lead`; the size-change signal is a signal to add a role. ID kept: MSG-13 cites it
- MSG-11a: `plan-owner = manager`; a business doubt changes the team, no BA named. ID kept: same duty
- MSG-11b: `plan-owner = team-lead`; asks the owner roster.md names, else the Team Lead, so no absent Tech Lead or BA is named
- MSG-12: `doubt-owner = ba`; takes gaps from the plan owner, not the Team Lead by name
- MSG-13: `plan-owner = team-lead`; raises gaps to the owner roster.md names, so no absent BA or Tech Lead is named
- MSG-16a: `doubt-owner = manager and design = yes`; a business doubt changes the team ([SIZE-14]), no move to L
- MSG-16b: `doubt-owner = ba and design = yes`; a feasibility doubt goes to the owner roster.md names, no absent Tech Lead named
- MSG-20a: `doubt-owner = manager and architecture = yes`; the Manager changes the team ([SIZE-14]), no move to L
- MSG-20b: `doubt-owner = ba and architecture = yes`; feasibility to the owner roster.md names; final goes to the Team Lead only if the team has one
- SPAWN-2a: `plan-owner = manager`; spawns dev and every role on `team:`, the Token Coach as ITER-6a and ITER-6b say; was the S list. ID kept: the frozen v8 snapshot cites it and lint reads snapshots
- SPAWN-2b: `plan-owner = team-lead`; the Manager spawns the Team Lead and every role on `team:`, the Token Coach as ITER-6a and ITER-6b say; was the M list. ID kept: the frozen v8 snapshot cites it and lint reads snapshots
- SPAWN-2c: `plan-owner = team-lead`; only the sentence that the Team Lead spawns Developers; was the L list. ID kept: the frozen v8 snapshot cites it and lint reads snapshots
- SPAWN-3: the team, not the size, goes in the first prompt; ID kept: same duty
- SPAWN-4: the Designer is spawned when `designer` is on `team:`, not by reading `design: yes`
- SPAWN-4a: the Architect is spawned when `architect` is on `team:`; cites SPAWN-2a and SPAWN-2b; no S, M, L words
- CORE-3: wording only, "team" replaces "size"; the owners it cites are unchanged
- REV-5a: on demand, attached to no role (`roles:` empty), cited from REV-22; off the Developer's 5 KiB, one `squad-process rule REV-5a` away
- EVID-5: on demand, attached to no role (`roles:` empty), cited from LC-19; off the Developer's 5 KiB, one `squad-process rule EVID-5` away
- CORE-6: wording only, shorter; same command pointers
- COST-5: wording only, "respawn once; the Team Lead splits the rest" for "respawn once, then the Team Lead splits the rest"; same duty
- EVID-2a: wording only, "Write" for "You write", shots as `![alt](img/<file>)`; same duty
- EVID-4: wording only, "under the AC" for "under their AC"; same duty
- LC-18: title "Dev work"; the "test new behaviour" clause moves from the hand-in line to "Implement as designed"; same duty
- MSG-3: drops the sentence "Name it after the type" (CORE-2 already fixes `<TYPE> <TASK-ID>`); the ticket number `NN` alone and never paste, point at files are unchanged
- START-6: wording only, "in a goal `$GOAL_DIR/goal.md` and `shared/`"; same files read
- START-10: title "Dev start"; one paragraph; the `git status` call is dropped because only the branch check matters, and `git branch --show-current` stays
- CORE-4: wording only, its owner decides; same duty
- CORE-5: wording only, shorter; same duty
- LC-3a: wording only, shorter; same duty
- LC-19c: wording only, shorter; the Manager still decides after 2 rounds; same duty
- LC-25: title Advisor; trigger "2 unanswered `BLOCKED`" for "the same `BLOCKED` sent twice with no `ANSWER`" (same trigger, shorter), "failed tries" for "failed attempts", "Note it in the task file, 3 lines" for "Add a 3-line note to the task file", "Advisor off: say so"; same duty
- lint: an empty `roles:` value is allowed (the line must still be there), so a rule can be on demand and attached to no role; reason: keeps REV-5a and EVID-5 off the Manager and Developer without moving a duty
- REV-22: adds the pointer to REV-5a for code that parses another tool's output
- LC-19: adds the pointer to EVID-5 for the screenshot per state
- LC-19b: adds the pointer to EVID-5 for the screenshot per state (design notes by the Manager)
- CORE-2: wording only, shorter; same message types and format
- REV-22a: title "Architecture review"; shorter, the subagent is still given architecture.md to check the diff conforms; same duty
- EVID-2b: wording only, `<file>` for `<review file>`, "After all `PASS`:" for "After every checker passed:"; same duty
- MSG-4a: wording only, shorter; same duty
- COST-5a: wording only, shorter; same duty
- MSG-4b: wording only, shorter; same duty
- MSG-11b: wording only, drops the "(technical, business or plan)" gloss; same duty
- SAFE-10: no setting denies reading code any more (the Read deny is gone); the rule stays, unenforced
- SAFE-11: scratch dirs come from `mktemp -d` only, so the settings can allow `rm` there

removed:
- SIZE-3: the Manager proposes the Designer from signals; replaced by SIZE-1
- SIZE-3a: the Manager proposes the Architect from signals; replaced by SIZE-1
- SIZE-4: signals and risk flags fold into the team proposal; replaced by SIZE-1
- SIZE-6d: twin of SIZE-6c; replaced by SIZE-6c
- SIZE-12: duties of a missing role are the duty owner chains; replaced by SIZE-22
- SIZE-15: moving down is removing a role; replaced by TEAM-7
- SIZE-19: QA blackbox off is a non-pick of the proposal; replaced by SIZE-1
- SIZE-20: Done without QA blackbox is a Done variant; replaced by TEAM-1
- SIZE-21b: twin of SIZE-21a; replaced by SIZE-21a
- SIZE-22a: Architect rows fold into the chain table; replaced by SIZE-22
- LC-20c: Done is told to the plan owner; replaced by LC-20a
- REV-14b: diff check folded into REV-14a, the plan owner hears of it in LC-20a and LC-20b; replaced by REV-14a
- REV-14c: diff check folded into REV-14a; replaced by REV-14a
- REV-19: hand in to QA whitebox alone is REV-19b, Done is in LC-20a and LC-20b; replaced by REV-19b

retargeted:
- SIZE-5b: `when: business-ac = ba and qa-black = yes` (was size = L and qa-b = yes)
- SIZE-6a: `when: plan-owner = manager` (was size in S, M)
- SIZE-6b: `when: plan-owner = team-lead` (was size = L)
- SIZE-7a: `when: code-check = manager` (was size = S)
- SIZE-7b: `when: code-check = qa-white` (was size in M, L)
- SIZE-8a: `when: behaviour-check = manager` (was size = S)
- SIZE-8b: `when: behaviour-check = qa-black` (was size in M, L and qa-b = yes)
- SIZE-10a: `when: ui-check = manager and design = yes` (was size = S and design = yes)
- SIZE-10b: `when: ui-check = qa-black and design = yes` (was size in M, L and design = yes)
- SIZE-23b: `when: tech-ac = qa-white` (was size = M)
- SIZE-24b: `when: promote-owner = qa-white` (was size = M)
- WHO-1a: `when: plan-owner = manager` (was size in S, M)
- WHO-2: `when: tech-lead = yes` (was size = L)
- WHO-2d: `when: tech-lead = no` (was size in S, M)
- WHO-2b: `when: promote-owner = qa-white` (was size in S, M)
- WHO-2c: `when: promote-owner = tech-lead` (was size = L)
- WHO-3a: `when: plan-owner = manager` (was size in S, M)
- WHO-3b: `when: plan-owner = team-lead` (was size = L)
- WHO-8a: `when: plan-owner = manager` (was size in S, M)
- WHO-8b: `when: plan-owner = team-lead` (was size = L)
- WHO-8c: `when: plan-owner = team-lead` (was size = L)
- START-2a: `when: plan-owner = manager` (was size in S, M)
- START-2b: `when: plan-owner = team-lead` (was size = L)
- START-2c: `when: plan-owner = team-lead` (was size = L)
- START-2d: `when: plan-owner = team-lead` (was size = L)
- FILE-5a: `when: plan-owner = manager` (was size in S, M)
- FILE-5b: `when: plan-owner = team-lead` (was size = L)
- FILE-5c: `when: plan-owner = team-lead` (was size = L)
- FILE-8: `when: handin-target in qas, team-lead` (was size in M, L)
- GOAL-3b: `when: goal = yes` (was goal = yes and size in M, L)
- GOAL-6a: `when: goal = yes` (was goal = yes and size = L)
- GOAL-6d: `when: goal = yes and tech-lead = no` (was goal = yes and size in S, M)
- PROMO-2: `when: promote-owner = tech-lead` (was size = L)
- PROMO-5: `when: plan-owner = team-lead` (was size = L)
- PROMO-8: no `when:`, QA whitebox only (was size in M, L)
- CLOSE-3a: `when: goal = yes` (was goal = yes and size = L)
- CLOSE-3c: `when: goal = yes and tech-lead = no` (was goal = yes and size in S, M)
- NOTE-3: no `when:`, the Team Lead only (was size = L)
- ITER-3: no `when:`, the Team Lead only (was size = L)
- LC-2: `when: plan-owner = team-lead and design = yes` (was size = L and design = yes); roles unchanged or noted above
- LC-2b: `when: plan-owner = manager and design = yes` (was size in S, M and design = yes); roles unchanged or noted above
- LC-3b: `when: handin-target = qas` (was size in M, L); roles unchanged or noted above
- LC-4: `when: handin-target = qas` (was size in M, L); roles unchanged or noted above
- LC-5: `when: plan-owner = team-lead and qa-black = yes` (was size = L); roles unchanged or noted above
- LC-5b: `when: plan-owner = manager and qa-black = yes` (was size = M); roles unchanged or noted above
- LC-6: `when: plan-owner = team-lead` (was size = L); roles unchanged or noted above
- LC-6b: `when: plan-owner = manager` (was size in S, M); roles unchanged or noted above
- LC-7a: `when: plan-owner = manager` (was size = S); roles unchanged or noted above
- LC-7b: `when: plan-owner = team-lead` (was size = L); roles unchanged or noted above
- LC-7c: `when: handin-target = qas` (was size = M); roles unchanged or noted above
- LC-8: `when: tech-ac = tech-lead` (was size = L); roles unchanged or noted above
- LC-8b: `when: tech-ac = qa-white` (was size = M); roles unchanged or noted above
- LC-8c: `when: tech-ac = dev` (was size = S); roles unchanged or noted above
- LC-9: `when: design-notes = tech-lead` (was size = L); roles unchanged or noted above
- LC-9b: `when: design-notes = dev` (was size in S, M); roles unchanged or noted above
- LC-10: `when: design-notes = tech-lead` (was size = L); roles unchanged or noted above
- LC-11: `when: tech-lead = yes and design = yes` (was size = L and design = yes); roles unchanged or noted above
- LC-11b: `when: plan-owner = manager and design = yes` (was size in S, M and design = yes); roles unchanged or noted above
- LC-11c: `when: plan-owner = manager and architecture = yes` (was size in S, M and architecture = yes); roles unchanged or noted above
- LC-11d: `when: plan-owner = team-lead and architecture = yes` (was size = L and architecture = yes); roles unchanged or noted above
- LC-12: `when: risk-owner = tech-lead` (was size = L); roles unchanged or noted above
- LC-13: `when: risk-owner = tech-lead` (was size = L); roles unchanged or noted above
- LC-14: `when: tech-lead = yes` (was size = L); roles unchanged or noted above
- LC-15: `when: plan-owner = team-lead` (was size = L); roles unchanged or noted above
- LC-16: `when: plan-owner = team-lead` (was size = L); roles unchanged or noted above
- LC-17: `when: plan-owner = team-lead` (was size = L); roles unchanged or noted above
- LC-17b: `when: plan-owner = manager` (was size in S, M); roles unchanged or noted above
- LC-19: `when: design-notes = tech-lead and design = yes` (was size = L and design = yes); roles unchanged or noted above
- LC-19b: `when: design-notes = dev and design = yes` (was size in S, M and design = yes); roles unchanged or noted above
- LC-20a: `when: handin-target = manager` (was size = S); roles unchanged or noted above
- LC-20b: `when: handin-target = qas` (was size = L and qa-b = yes); roles unchanged or noted above
- LC-21: `when: qa = light and handin-target = qas` (was qa = light and size in M, L); roles unchanged or noted above
- LC-22a: `when: qa-white = yes and qa = light` (was qa = light and size in M, L); roles unchanged or noted above
- LC-22b: `when: plan-owner = team-lead and qa = light` (was qa = light and size = L); roles unchanged or noted above
- LC-22c: `when: plan-owner = manager and qa = light` (was qa = light and size = M); roles unchanged or noted above
- REV-1: `when: handin-target = manager` (was size = S); roles unchanged or noted above
- REV-2: `when: qa-white = yes` (was size in M, L); roles unchanged or noted above
- REV-2b: `when: risk-owner = tech-lead` (was size = L); roles unchanged or noted above
- REV-3: `when: tech-lead = yes` (was size = L); roles unchanged or noted above
- REV-3b: `when: handin-target = qas` (was size = M); roles unchanged or noted above
- REV-4: `when: qa-white = yes` (was size in M, L); roles unchanged or noted above
- REV-5a: `when: qa-white = no` (was size = S); roles unchanged or noted above
- REV-5b: `when: qa-white = yes` (was size in M, L); roles unchanged or noted above
- REV-6: `when: qa-white = yes` (was size in M, L); roles unchanged or noted above
- REV-7: `when: tech-ac = tech-lead` (was size = L); roles unchanged or noted above
- REV-8: `when: business-ac = ba and qa-black = yes` (was size = L and qa-b = yes); roles unchanged or noted above
- REV-9: `when: qa-black = yes` (was size in M, L and qa-b = yes); roles unchanged or noted above
- REV-10: `when: qa-white = yes` (was size in M, L); roles unchanged or noted above
- REV-11: `when: qa-black = yes` (was size in M, L and qa-b = yes); roles unchanged or noted above
- REV-12: `when: handin-target = qas` (was size in M, L); roles unchanged or noted above
- REV-13a: `when: handin-target = manager` (was size = S); roles unchanged or noted above
- REV-13b: `when: qa-white = yes and qa-black = yes` (was size in M, L and qa-b = yes); roles unchanged or noted above
- REV-14a: `when: (none)` (was size = S); roles unchanged or noted above
- REV-16: `when: tech-lead = yes` (was size = L); roles unchanged or noted above
- REV-17: `when: handin-target = qas` (was size in M, L); roles unchanged or noted above
- REV-18a: `when: qa-white = yes and qa-black = yes` (was size in M, L); roles unchanged or noted above
- REV-18b: `when: qa-white = yes and qa-black = yes` (was size in M, L); roles unchanged or noted above
- REV-19b: `when: qa-white = yes and qa-black = no` (was size = M and qa-b = no); roles unchanged or noted above
- REV-20: `when: behaviour-check = qa-white` (was size in M, L and qa-b = no); roles unchanged or noted above
- REV-21: `when: business-ac = ba and qa-black = no` (was size = L and qa-b = no); roles unchanged or noted above
- REV-21b: `when: business-ac = ticket and qa-black = no` (was size = M and qa-b = no); roles unchanged or noted above
- REV-22: `when: qa-white = no` (was size = S); roles unchanged or noted above
- REV-22a: `when: qa-white = no and architecture = yes` (was size = S and architecture = yes); roles unchanged or noted above
- EVID-2a: `when: handin-target = qas` (was size in M, L); roles unchanged or noted above
- EVID-2b: `when: tech-ac = tech-lead` (was size = L); roles unchanged or noted above
- EVID-2d: `when: tech-ac = qa-white` (was size = M); roles unchanged or noted above
- EVID-2c: `when: tech-lead = yes` (was size = L); roles unchanged or noted above
- EVID-2e: `when: tech-ac = qa-white` (was size = M); roles unchanged or noted above
- EVID-3a: `when: handin-target = manager` (was size = S); roles unchanged or noted above
- EVID-3b: `when: qa-white = yes and qa-black = yes` (was size in M, L and qa-b = yes); roles unchanged or noted above
- EVID-4: `when: behaviour-check = manager` (was size = S); roles unchanged or noted above
- EVID-5: `when: ui-check = manager and design = yes` (was size = S and design = yes); roles unchanged or noted above
- EVID-6: `when: behaviour-check = qa-white` (was size in M, L and qa-b = no); roles unchanged or noted above
- EVID-7: `when: qa-white = yes and qa-black = no` (was size in M, L and qa-b = no); roles unchanged or noted above
- MSG-4a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- MSG-4b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-5: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-7a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- MSG-7b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-8a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- MSG-8b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-14: `when: tech-lead = yes` (was size = L); roles unchanged
- MSG-15: `when: ba = yes` (was size = L); roles unchanged
- MSG-17: `when: design-notes = tech-lead and design = yes` (was size = L and design = yes); roles unchanged
- MSG-17b: `when: design-notes = dev and design = yes` (was size in S, M and design = yes); roles unchanged
- MSG-18: `when: plan-owner = manager` (was size in S, M); roles unchanged
- MSG-19: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-4a: `when: tech-lead = yes` (was size = L); roles unchanged
- COST-4b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-5: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-5a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- COST-6a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- COST-6b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-10a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- COST-10b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-13a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- COST-13b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- COST-14a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- COST-14b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- SUITE-1: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-1b: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-2a: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-2c: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-2d: `when: suite-owner = dev` (was size = S); roles unchanged
- SUITE-2b: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-2e: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-3: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-4: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-4b: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-5: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-5b: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-3b: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SUITE-6: `when: suite-owner = tech-lead` (was size = L); roles unchanged
- SUITE-6b: `when: suite-owner = qa-white` (was size = M); roles unchanged
- SPAWN-5a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- SPAWN-5b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- SPAWN-8a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- SPAWN-8b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- SPAWN-9: `when: plan-owner = team-lead` (was size = L); roles unchanged
- SPAWN-10a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- SPAWN-10b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- SAFE-9: `when: (none)` (was size in M, L); roles unchanged
- SAFE-10: `when: (none)` (was size in M, L); roles unchanged
- MSG-6: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-11a: `when: plan-owner = manager` (was size in S, M); roles unchanged
- MSG-11b: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-12: `when: doubt-owner = ba` (was size = L); roles unchanged
- MSG-13: `when: plan-owner = team-lead` (was size = L); roles unchanged
- MSG-16a: `when: doubt-owner = manager and design = yes` (was size in S, M and design = yes); roles unchanged
- MSG-16b: `when: doubt-owner = ba and design = yes` (was size = L and design = yes); roles unchanged
- MSG-20a: `when: doubt-owner = manager and architecture = yes` (was size in S, M and architecture = yes); roles unchanged
- MSG-20b: `when: doubt-owner = ba and architecture = yes` (was size = L and architecture = yes); roles unchanged
- SPAWN-2a: `when: plan-owner = manager` (was size = S); roles unchanged
- SPAWN-2b: `when: plan-owner = team-lead` (was size = M and qa-b = yes); roles unchanged
- SPAWN-2c: `when: plan-owner = team-lead` (was size = L and qa-b = yes); roles unchanged

## v8 — 2026-10-27

The optional Architect (`architecture: yes`); every rule below composes only with the flag on, so a scope with it `no` is unchanged.

added:
- SIZE-3a: the `architecture:` flag, PO only (only with `architecture: yes`)
- SIZE-9a: the Architect delivers `architecture.md`
- SIZE-22a: duty owners with an Architect (rows replace SIZE-22's)
- SIZE-23c: `architecture.md` conformance in the technical AC, M
- SIZE-23d: `architecture.md` conformance in the technical AC, L
- REV-22a: the S review subagent checks conformance to `architecture.md`
- WHO-2e: Architect owns the architecture; the PO decides irreversible choices
- SPAWN-4a: when and how the Manager spawns and retires the Architect
- START-4a: Architect role-short `arch`
- START-5a: Architect lifetime row
- START-20: Architect start
- LC-11c: S and M plan waits for `architecture.md` final
- LC-11d: L plan waits for `architecture.md` final
- LC-19c: Developer builds inside `architecture.md`
- MSG-20: follow `architecture.md` or `ASK` the Architect; 2 rounds then the Manager
- MSG-20a: Architect doubts and final, S and M
- MSG-20b: Architect doubts and final, L

changed:
- none

removed:
- none

retargeted:
- FILE-11: the Architect drafts ADR text in `tasks/` too
- COST-1: the Architect carries it too (only with `architecture: yes`)
- COST-2: the Architect carries it too (only with `architecture: yes`)
- COST-3: the Architect carries it too (only with `architecture: yes`)
- COST-7: the Architect carries it too (only with `architecture: yes`)
- COST-9: the Architect carries it too (only with `architecture: yes`)
- MSG-1: the Architect carries it too (only with `architecture: yes`)
- MSG-10: the Architect carries it too (only with `architecture: yes`)
- MSG-2: the Architect carries it too (only with `architecture: yes`)
- MSG-9: the Architect carries it too (only with `architecture: yes`)
- SAFE-2: the Architect carries it too (only with `architecture: yes`)
- SAFE-5: the Architect carries it too (only with `architecture: yes`)
- START-7: the Architect carries it too (only with `architecture: yes`)
- START-9: the Architect carries it too (only with `architecture: yes`)

## v7 — 2026-10-22

Format from v7: `added:`, `changed:`, `removed:`, `retargeted:` list rule IDs with the why per item; `none` when empty.
`squad-process upgrade` reads the rule files themselves; these lines are the PO-facing reason.

added:
- CORE-1: converted from P:206
- CORE-2: converted from P:164, P:168, P:169 ...
- CORE-3: converted from P:192
- CORE-4: converted from P:181
- CORE-5: converted from P:40
- FILE-1: converted from P:16, P:17, P:18 ...
- FILE-2: converted from P:31, P:32, P:33 ...
- FILE-3: converted from P:41, P:43
- FILE-4: converted from P:42, agents/manager.md:28, agents/team-lead.md:28
- FILE-5a: converted from agents/manager.md:28
- FILE-5b: converted from agents/manager.md:28
- FILE-5c: converted from agents/team-lead.md:28
- FILE-6: converted from P:47, P:48, P:49 ...
- FILE-7: converted from P:53, P:54
- FILE-8: converted from P:52
- FILE-9: converted from P:55, P:56, P:57
- FILE-10: converted from P:61, P:62, P:63
- START-1: converted from P:67, P:70, P:71
- START-2a: converted from P:69, agents/manager.md:27
- START-2b: converted from P:69, P:79, agents/team-lead.md:24
- START-2c: converted from agents/manager.md:27, agents/manager.md:52
- START-2d: converted from fix b
- START-3: converted from P:75, P:78, P:79
- START-4: converted from P:76, P:77
- START-5: converted from P:85, P:86, P:87 ...
- START-6: converted from agents/team-lead.md:12, agents/tech-lead.md:10, agents/ba.md:10 ...
- START-7: converted from agents/team-lead.md:12, agents/tech-lead.md:10, agents/ba.md:10 ...
- START-8: converted from agents/qa-blackbox.md:10
- START-9: converted from agents/team-lead.md:13, agents/tech-lead.md:12, agents/ba.md:11 ...
- START-10: converted from agents/dev.md:11, agents/dev.md:12, agents/dev.md:13
- START-11: converted from agents/ba.md:12
- START-12: converted from agents/designer.md:12
- START-13: converted from agents/qa-blackbox.md:11
- START-14: converted from agents/qa-whitebox.md:11
- START-15: converted from agents/team-lead.md:14
- START-16: converted from agents/tech-lead.md:11
- START-17: converted from agents/token-coach.md:10, agents/token-coach.md:11
- START-18: converted from agents/manager.md:10, agents/manager.md:11, agents/manager.md:12 ...
- START-19: converted from agents/manager.md:20, agents/manager.md:21
- SIZE-1: converted from P:95
- SIZE-2: converted from P:99, P:100, P:101
- SIZE-3: converted from P:103
- SIZE-4: converted from P:105, P:106, P:107
- SIZE-5a: converted from P:113
- SIZE-5b: converted from P:113
- SIZE-6a: converted from P:114, agents/tech-lead.md:18
- SIZE-6b: converted from P:114, P:121
- SIZE-7a: converted from P:115
- SIZE-7b: converted from P:115
- SIZE-8a: converted from P:116, agents/dev.md:24
- SIZE-8b: converted from P:116
- SIZE-9: converted from P:117
- SIZE-10a: converted from P:118, agents/dev.md:20
- SIZE-10b: converted from P:118
- SIZE-11a: converted from P:119, agents/tech-lead.md:19
- SIZE-11b: converted from P:119, agents/ba.md:23
- SIZE-12: converted from P:109 (heading)
- SIZE-13: converted from P:125, agents/manager.md:25
- SIZE-14: converted from P:125, agents/tech-lead.md:19
- SIZE-15: converted from P:126, agents/manager.md:25
- SIZE-16: converted from P:127, P:128, agents/manager.md:25 ...
- SIZE-17a: converted from agents/ba.md:21
- SIZE-17b: converted from agents/team-lead.md:6
- SIZE-17c: converted from agents/qa-whitebox.md:25
- SIZE-17d: converted from agents/qa-blackbox.md:22
- SIZE-18: converted from agents/manager.md:26
- GOAL-1: converted from P:132, P:133, agents/manager.md:62 ...
- GOAL-2: converted from P:134, P:135, P:136
- GOAL-3a: converted from P:136, agents/tech-lead.md:21
- GOAL-3b: converted from P:136, agents/qa-whitebox.md:23
- GOAL-4: converted from P:142
- GOAL-5: converted from P:137, P:138, agents/manager.md:55
- GOAL-6a: converted from P:139, P:140, agents/tech-lead.md:24
- GOAL-6b: converted from agents/dev.md:30
- GOAL-6c: converted from P:139
- GOAL-7: converted from P:141, agents/manager.md:32
- PROMO-1: converted from P:146
- PROMO-2: converted from P:148, agents/tech-lead.md:22
- PROMO-3a: converted from P:148, agents/ba.md:22
- PROMO-3b: converted from P:148
- PROMO-4: converted from P:149
- PROMO-5: converted from agents/dev.md:30
- PROMO-6: converted from P:150, P:151, agents/manager.md:67
- PROMO-7: converted from P:152
- PROMO-8: converted from agents/qa-whitebox.md:24
- CLOSE-1: converted from P:156, agents/manager.md:72
- CLOSE-2: converted from P:157, agents/manager.md:72
- CLOSE-3a: converted from P:158, agents/tech-lead.md:23
- CLOSE-3b: converted from P:158, agents/manager.md:66
- CLOSE-4: converted from P:159, agents/manager.md:68
- CLOSE-5: converted from P:160
- MSG-1: converted from P:164, P:168, P:169 ...
- MSG-2: converted from P:176
- MSG-3: converted from P:177, log row 46
- MSG-4a: converted from P:178
- MSG-4b: converted from P:178
- MSG-5: converted from P:179
- MSG-6: converted from P:180, agents/team-lead.md:35, agents/team-lead.md:39 ...
- MSG-7a: converted from P:182, agents/manager.md:32
- MSG-7b: converted from P:182, agents/manager.md:32
- MSG-8a: converted from P:183
- MSG-8b: converted from P:183, agents/team-lead.md:26
- MSG-9: converted from P:184
- MSG-10: converted from P:185
- MSG-11a: converted from agents/dev.md:21
- MSG-11b: converted from agents/dev.md:21
- MSG-12: converted from agents/ba.md:20
- MSG-13: converted from agents/team-lead.md:20
- MSG-14: converted from agents/tech-lead.md:30
- MSG-15: converted from agents/tech-lead.md:33
- MSG-16a: converted from agents/designer.md:20
- MSG-16b: converted from agents/designer.md:20
- MSG-17: converted from agents/designer.md:19
- MSG-18: converted from agents/manager.md:29
- MSG-19: converted from agents/team-lead.md:27
- WHO-1a: converted from P:193, P:197
- WHO-1b: converted from P:191, P:193, P:197
- WHO-2: converted from P:192, P:198
- WHO-2b: converted from P:196
- WHO-2c: converted from P:196
- WHO-3a: converted from P:194
- WHO-3b: converted from P:194
- WHO-4: converted from P:195
- WHO-5: converted from P:199, P:200, agents/manager.md:31
- WHO-6: converted from P:5, agents/manager.md:30
- WHO-7: converted from P:202
- WHO-8: converted from agents/manager.md:32
- WHO-8a: converted from agents/manager.md:32
- WHO-8b: converted from agents/manager.md:32
- WHO-8c: converted from agents/team-lead.md:29
- LC-1: converted from P:208
- LC-2: converted from P:209
- LC-3a: converted from P:210, agents/dev.md:31
- LC-3b: converted from P:210, log row 35
- LC-4: converted from P:211
- LC-5: converted from P:212
- LC-6: converted from P:213
- LC-7a: converted from P:218, agents/manager.md:90
- LC-7b: converted from P:218, agents/manager.md:90, agents/team-lead.md:26
- LC-8: converted from log row 39
- LC-9: converted from log row 42
- LC-10: converted from agents/tech-lead.md:17
- LC-11: converted from agents/tech-lead.md:29
- LC-12: converted from agents/tech-lead.md:31
- LC-13: converted from agents/tech-lead.md:32
- LC-14: converted from agents/tech-lead.md:18, agents/tech-lead.md:26
- LC-15: converted from agents/team-lead.md:21, agents/team-lead.md:22
- LC-16: converted from agents/team-lead.md:21, agents/team-lead.md:22
- LC-17: converted from agents/team-lead.md:25, agents/team-lead.md:54
- LC-18: converted from agents/dev.md:18, agents/dev.md:19, agents/dev.md:22
- LC-19: converted from agents/dev.md:20
- LC-20a: converted from agents/dev.md:35
- LC-20b: converted from agents/dev.md:35
- LC-21: converted from P:216
- LC-22a: converted from P:217
- LC-22b: converted from P:217
- LC-23: converted from agents/designer.md:17, agents/designer.md:18
- REV-1: converted from agents/tech-lead.md:19, agents/tech-lead.md:29
- REV-2: converted from agents/qa-whitebox.md:17, agents/qa-whitebox.md:18, agents/qa-whitebox.md:19 ...
- REV-3: converted from log row 38
- REV-4: converted from P:214, agents/tech-lead.md:27, agents/qa-whitebox.md:22
- REV-5a: converted from P:214, agents/tech-lead.md:27
- REV-5b: converted from P:214, agents/tech-lead.md:27, agents/qa-whitebox.md:22
- REV-6: converted from P:215, agents/tech-lead.md:27, agents/qa-whitebox.md:22
- REV-7: converted from agents/tech-lead.md:28, agents/qa-whitebox.md:16
- REV-8: converted from agents/ba.md:19, agents/qa-blackbox.md:20
- REV-9: converted from agents/qa-blackbox.md:21
- REV-10: converted from agents/qa-whitebox.md:26
- REV-11: converted from agents/qa-blackbox.md:23
- REV-12: converted from agents/qa-whitebox.md:27, agents/qa-blackbox.md:24
- REV-13a: converted from agents/dev.md:24, agents/dev.md:26
- REV-13b: converted from agents/dev.md:26
- REV-14a: converted from agents/dev.md:28
- REV-14b: converted from agents/dev.md:28
- REV-15: converted from agents/dev.md:27
- REV-16: converted from log row 48
- REV-17: converted from log row 48
- REV-18a: converted from log row 49
- REV-18b: converted from log row 49
- EVID-1: converted from P:219
- EVID-2a: converted from P:220
- EVID-2b: converted from P:220, agents/dev.md:29
- EVID-2c: converted from P:220, agents/tech-lead.md:19
- EVID-3a: converted from P:221
- EVID-3b: converted from P:221
- EVID-4: converted from agents/dev.md:24
- EVID-5: converted from agents/dev.md:20
- ITER-1: converted from P:225, P:227, P:228 ...
- ITER-2: converted from agents/manager.md:94
- ITER-3: converted from agents/team-lead.md:45
- ITER-4: converted from agents/manager.md:95
- ITER-5: converted from agents/manager.md:96, agents/manager.md:97
- ITER-6: converted from P:234
- ITER-6a: converted from P:234
- ITER-6b: converted from P:234
- ITER-7: converted from P:235, agents/token-coach.md:16, agents/token-coach.md:18
- ITER-8: converted from agents/token-coach.md:15, agents/token-coach.md:16, agents/token-coach.md:17
- ITER-9: converted from P:237, agents/token-coach.md:22, agents/token-coach.md:23 ...
- ITER-10: converted from P:236
- ITER-11: converted from agents/manager.md:98, agents/manager.md:99
- ITER-12: converted from agents/manager.md:100
- COST-1: converted from P:241, agents/team-lead.md:15, agents/tech-lead.md:13 ...
- COST-2: converted from P:243
- COST-3: converted from P:244
- COST-4a: converted from log row 37
- COST-4b: converted from log row 34
- COST-5: converted from P:244, log row 40
- COST-6a: converted from log row 40, log row 47
- COST-6b: converted from log row 40, log row 47
- COST-7: converted from log row 44
- COST-8: converted from P:245, log row 33, log row 41
- COST-9: converted from P:246
- COST-10a: converted from log row 45
- COST-10b: converted from log row 45
- COST-11: converted from P:247
- COST-12: converted from P:248
- NOTE-1: converted from P:59, P:252, P:254 ...
- NOTE-2: converted from P:257, P:258, agents/manager.md:111
- NOTE-3: converted from agents/team-lead.md:54
- SAFE-1a: converted from P:262, agents/dev.md:25
- SAFE-1b: converted from agents/manager.md:104
- SAFE-2: converted from P:268, agents/manager.md:31
- SAFE-3: converted from P:275
- SAFE-4: converted from P:276
- SAFE-5: converted from log row 43
- SAFE-6: converted from agents/manager.md:105
- SAFE-7: converted from agents/manager.md:14, agents/manager.md:106
- SAFE-8: converted from agents/designer.md:25
- SAFE-9: converted from agents/qa-whitebox.md:35
- SAFE-10: converted from agents/qa-blackbox.md:16
- SUITE-1: converted from P:269
- SUITE-2a: converted from P:270, agents/dev.md:23
- SUITE-2b: converted from P:270
- SUITE-3: converted from P:271, agents/tech-lead.md:25
- SUITE-4: converted from P:272, agents/tech-lead.md:25
- SUITE-5: converted from P:273, agents/tech-lead.md:25
- SUITE-6: converted from P:274
- MRG-1: converted from P:263, P:264
- MRG-2: converted from P:265
- MRG-3: converted from P:266
- MRG-4: converted from P:267
- SPAWN-1: converted from agents/manager.md:44, agents/manager.md:46, agents/manager.md:47 ...
- SPAWN-2a: converted from agents/manager.md:50
- SPAWN-2b: converted from agents/manager.md:50
- SPAWN-3: converted from agents/manager.md:51
- SPAWN-4: converted from agents/manager.md:54
- SPAWN-5a: converted from agents/manager.md:55
- SPAWN-5b: converted from agents/team-lead.md:23
- SPAWN-6: converted from agents/manager.md:56
- SPAWN-7: converted from agents/manager.md:57
- SPAWN-8a: converted from agents/manager.md:58
- SPAWN-8b: converted from agents/manager.md:58, agents/team-lead.md:23
- SPAWN-9: converted from agents/team-lead.md:33
- SPAWN-10a: converted from agents/manager.md:84, agents/manager.md:86, agents/manager.md:87 ...
- SPAWN-10b: converted from agents/manager.md:78, agents/manager.md:80, agents/manager.md:81 ...
- SPAWN-11: converted from agents/manager.md:76
- CLOSE-3c: new for the size model: closing by size
- COST-5a: new for the size model: cost rules retargeted: Manager retires and respawns at S and M
- EVID-2d: new for the size model: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-2e: new for the size model: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- GOAL-3c: new for the size model: goal duties by size
- GOAL-6d: new for the size model: goal duties by size
- ITER-3b: new for the size model: iteration duties by size
- LC-11b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-17b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-19b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-20c: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-22c: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-25: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-26: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-2b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-5b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-6b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-7c: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-8b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-8c: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-9b: new for the size model: lifecycle duties retargeted by size; 3 returns and advisor rules
- MSG-17b: new for the size model: message routes by size: S and M to the Manager, L to the Team Lead
- PROMO-5b: new for the size model: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- REV-14c: new for the size model: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-19b: new for the size model: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-21b: new for the size model: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-22: new for the size model: the S review subagent runs on Sonnet at high effort (`model: sonnet`, `effort: high`, a new agent not a fork; PO 2026-10-22); Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-2b: new for the size model: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-3b: new for the size model: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- SIZE-17e: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-21a: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-21b: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-22: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-23b: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-24b: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-5c: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-6c: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-6d: new for the size model: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SPAWN-2c: new for the size model: spawning by size: Manager at S and M, Team Lead at L
- SUITE-1b: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-2c: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-2d: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-2e: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-3b: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-4b: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-5b: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-6b: new for the size model: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- WHO-2d: new for the size model: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- START-3b: new (ticket 20): the Manager shows the team's models with the size, the PO's answer goes to scope.md
- ITER-6c: new: the Manager waits for the Token Coach's message and never polls for its file

changed:
- none

removed:
- SIZE-21: replaced by SIZE-21a and SIZE-21b (QA blackbox off, split by size)

retargeted:
- SAFE-11: scratch dirs: `cd` out before `rm`; Claude Code denies removing the cwd or an ancestor
- SIZE-1: points at START-3b: the size proposal carries the team's models
- ITER-6: the spawn line carries --prompt (scope, output file, message back); the Coach no longer starts idle
- SIZE-23c: QA whitebox checks the diff against `architecture.md` whenever it is on the team (`qa-white = yes and architecture = yes`); adds it to the AC when it owns it
- SIZE-23d: acts for the Tech Lead only (`tech-ac = tech-lead and architecture = yes`); QA whitebox's check moved to SIZE-23c so no absent role acts
- SIZE-17a: also gated on `ba = yes`, so it composes only for a BA on the team
- SIZE-17b: also gated on `team-lead = yes`
- SIZE-17c: also gated on `qa-white = yes`
- SIZE-17d: also gated on `qa-black = yes`
- SIZE-17e: also gated on `tech-lead = yes`
- SIZE-18: extra hands only exist at L: when size = L
- SPAWN-4: the Manager's plan, not the absent Tech Lead's (S and M)
- CLOSE-1: closing keeps the Manager on scope and goal close (squad-close spares it); squad close still retires all
- CLOSE-2: closing keeps the Manager on scope and goal close (squad-close spares it); squad close still retires all
- CLOSE-3a: closing by size
- CLOSE-4: closing keeps the Manager on scope and goal close (squad-close spares it); squad close still retires all
- CLOSE-5: closing keeps the Manager on scope and goal close (squad-close spares it); squad close still retires all
- CORE-3: core rule wording by size
- COST-10a: cost rules retargeted: Manager retires and respawns at S and M
- COST-10b: cost rules retargeted: Manager retires and respawns at S and M
- COST-11: cost rules retargeted: Manager retires and respawns at S and M
- COST-13a: cost rules retargeted: Manager retires and respawns at S and M
- COST-13b: cost rules retargeted: Manager retires and respawns at S and M
- COST-14a: cost rules retargeted: Manager retires and respawns at S and M
- COST-14b: cost rules retargeted: Manager retires and respawns at S and M
- COST-4a: cost rules retargeted: Manager retires and respawns at S and M
- COST-4b: cost rules retargeted: Manager retires and respawns at S and M
- COST-5: cost rules retargeted: Manager retires and respawns at S and M
- COST-6a: cost rules retargeted: Manager retires and respawns at S and M
- COST-6b: cost rules retargeted: Manager retires and respawns at S and M
- EVID-1: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-2b: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-2c: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-3a: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-3b: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-4: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-5: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- EVID-7: evidence assembled and confirmed by the size's owner (Manager S, M; Tech Lead L)
- FILE-10: file owners by size
- FILE-5a: file owners by size
- FILE-5b: file owners by size
- FILE-5c: file owners by size
- FILE-6: file owners by size
- FILE-7: file owners by size
- FILE-8: file owners by size
- FILE-9: file owners by size
- GOAL-2: goal duties by size
- GOAL-3a: goal duties by size
- GOAL-3b: goal duties by size
- GOAL-4: goal duties by size
- GOAL-5: goal duties by size
- GOAL-6a: goal duties by size
- GOAL-6b: goal duties by size
- GOAL-6c: goal duties by size
- ITER-11: iteration duties by size
- ITER-3: iteration duties by size
- LC-1: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-10: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-11: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-12: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-13: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-14: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-15: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-16: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-17: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-18: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-19: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-2: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-20a: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-20b: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-21: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-22a: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-22b: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-4: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-5: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-6: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-7a: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-7b: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-8: lifecycle duties retargeted by size; 3 returns and advisor rules
- LC-9: lifecycle duties retargeted by size; 3 returns and advisor rules
- MSG-11a: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-11b: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-12: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-13: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-14: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-15: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-16a: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-16b: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-17: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-18: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-19: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-3: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-4a: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-4b: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-5: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-6: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-7a: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-7b: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-8a: message routes by size: S and M to the Manager, L to the Team Lead
- MSG-8b: message routes by size: S and M to the Manager, L to the Team Lead
- NOTE-1: notes by size
- NOTE-3: notes by size
- PROMO-1: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-2: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-3a: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-3b: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-4: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-5: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- PROMO-6: promote.md owner by size: Developer S, QA whitebox M, Tech Lead L
- REV-1: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-13a: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-14a: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-14b: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-15: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-16: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-19: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-2: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-21: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-3: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-4: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-5a: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-6: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-7: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- REV-8: code and behaviour check by size: Developer + Sonnet review (high effort) at S, QA whitebox/blackbox at M and L
- SAFE-10: safety wording by size
- SAFE-9: safety wording by size
- SIZE-10a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-11a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-11b: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-12: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-13: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-14: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-15: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-16: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-17a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-17b: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-2: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-4: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-5a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-5b: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-6a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-6b: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-7a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SIZE-8a: sizes S/M/L: S = Manager + Developers, M adds both QAs, L every role; duties move to the present role
- SPAWN-10a: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-10b: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-2a: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-2b: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-5a: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-5b: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-8a: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-8b: spawning by size: Manager at S and M, Team Lead at L
- SPAWN-9: spawning by size: Manager at S and M, Team Lead at L
- START-10: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-2a: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-2b: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-2c: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-2d: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-6: start and spawn rules by size: Manager spawns and caps Developers at S and M
- START-5: lifetime row: the Manager stays, chat-only, after a scope close until the PO retires it
- SUITE-1: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-2a: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-2b: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-3: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-4: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-5: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- SUITE-6: full suite owner by size: Developer S, QA whitebox M, Tech Lead L
- WHO-1a: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-1b: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-2: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-2b: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-2c: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-3a: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-3b: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-8a: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-8b: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
- WHO-8c: owner table per size: Manager (S, M) or Team Lead/Tech Lead (L)
