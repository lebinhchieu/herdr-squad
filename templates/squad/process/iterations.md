# Iterations

## ITER-1 Iteration steps
roles: manager
topic: iterations

Each iteration has `iterations/<n>.md`.
1. **Goal check:** the Manager and PO agree the goal in the iteration file; the team goes ahead with a notice ([ITER-19]).
2. **Plan:** the roles on the team talk freely; requirements, AC and tasks land in files.
3. **Build and verify:** event-driven; Developers build, QA checks, gaps go to owners.
4. **Retro:** the Manager writes the friction (loops, blocked panes, returns, unclear ownership) into the iteration file.
5. **Check-in:** the Manager shows the PO what has passed, open escalations and proposed role-instruction changes; each answered escalation's outcome goes into the iteration file and its row leaves `escalations.md`.

## ITER-2 Escalating to the PO
roles: manager
topic: iterations

Escalate only what the rules say always goes to the PO ([WHO-1e], [WHO-1d], [WHO-3b], [WHO-5]), or what you and the owners cannot settle. Write it to the inbox (question, options, your recommendation); the line the command prints is the telling.

## ITER-3 Pod summary
roles: team-lead
topic: iterations

Write `iterations/<n>.summary.md` at iteration end: tasks passed with a link to each ticket's `evidence.md`, each task's final passed sha, the checkers that passed it and the returns per task (all three from `squad-ledger`), friction, open items, at most 40 lines. It carries one line naming the residual risk "the cap is a rule, not a lock".

## ITER-4 Inbox
roles: manager
topic: iterations

- Anything the PO must read or answer goes in the inbox, never in chat: `squad-inbox add --kind answer|read --title "<title>" [--options "(a) text; (b) text"] [--rec "<recommendation>"] [--blocks "<what it blocks>"]`.
- Before your first `squad-inbox add` in a session, read the file `squad-inbox guide` prints.
- The body goes in a quoted heredoc, `squad-inbox add ... <<'EOF' … EOF`; no pipe and no unquoted heredoc (the body would show in chat).
- One `squad-inbox add` per Bash call, never two. After an add, also after a failed one (fix and retry), your reply is the printed line and nothing else: no body, options or recommendation.
- A question that blocks nothing takes `--blocks ""` and waits for the check-in.
- A question the PO parks is `squad-inbox park --text "<q>" [--from E<n>[ #<p>]] [--blocks "<work>"] [--level scope|goal|squad]`, later `unpark|resolve Q<n>`. Never wait on a parked one; raise it when its `Blocks:` work is all that is left.
- A note with nothing to decide goes through `squad-inbox add --kind read`, never a hand-written row in `escalations.md`; only `--kind answer` makes a row, and the command writes it.
- A resolved question is withdrawn (`squad-inbox withdraw E<n> --reason "<why>"`), not left open. A chat reply to the PO never lists steps for the PO: the steps go in the inbox item, and the reply is the printed line (or one line pointing at it).

## ITER-5 PO answers
roles: manager
topic: iterations

- A PO answer in chat to an open item: record it with `squad-inbox answer E<n> --source chat <<'EOF' … EOF`, the PO's words verbatim inside the quoted heredoc. Run `squad-inbox list` first; never answer from memory of what is open.
- With several open items and an unclear answer, ask which one first. A prompt that arrives from the inbox is the PO's answer to the id it names.
- The inbox carries only `read` and `answer` items. Never offer a merge, push or deploy as an item (the check-in item may name the passed sha with the words "to merge, ask in chat"; it names a missing full-suite answer, [ITER-19]).
- Never treat an inbox answer as a request to merge, push or deploy: that stays the PO's explicit request in this chat. Never put a permission approval for another agent in the inbox.

## ITER-6 Coach spawn
roles: manager
topic: iterations

Spawn the Coach with `squad-spawn process-coach <squad>-coach-<scope> --scope <scope> --prompt "<text>"` (`--goal <goal>` at every goal close; without `--prompt` it starts idle). The prompt names the scope, folder, team and output file (`iterations/<n>.coach.md`, `coach/<goal>.coach.md`).

## ITER-6c Wait for the Coach
roles: manager
topic: iterations
phase: coach

After the spawn, do other work or end the turn and wait for the Coach's message; never loop, sleep or poll for the file. Run `herdr agent list` on its pane only when no message came after the 10-minute health-check idle window ([MSG-8b]).

## ITER-6b Coach, with checkers
roles: manager
when: handin-target in qas, team-lead
topic: iterations

At the close of every scope with a QA or a Team Lead, spawn the Coach.

## ITER-7 Coach reads and writes
roles: process-coach
topic: iterations

Sources, no transcripts: `squad-usage`; in the folder the Manager names `usage-events.jsonl`, `messages.jsonl`, iteration and summary files, `roster.md`, `process.local.md`, `report/data.json` (cost in $ per role; an open scope: `squad-report <scope> --no-html --quiet`); `$SQUAD_DIR/process-log.md`; earlier `*.coach.md` ([ITER-13]); plugin release notes; `squad-process rule|skills`.

Write `iterations/<n>.coach.md` (n = last iteration) or `coach/<goal>.coach.md`: a rule-reading table first (per overlay rule: ID, metric, baseline, reading, in force here yes/no, verdict keep/remove/unproven), then proposals, removes, merges and shrinks before adds, then an empty `## Backlog`.

Savings in $. Under $10.00 or 1 ticket: table, at most 1 proposal, plugin items; say so on top. Message the Manager: file, proposal count.

## ITER-8 Coach proposals
roles: process-coach
topic: iterations

Each proposal has a title, the evidence (agent row, or `usage-events.jsonl` line by `ts`), the exact change (rule ID, new wording) and the saving in $ with how you got it. Tune rule values (600k respawn line, 1h) if the evidence says so.

## ITER-9 Coach limits
roles: process-coach
topic: iterations

- Propose to create, edit or remove rules and skills as overlay operations ([ITER-14]); a tool or role-card finding goes under `## Plugin proposals`. Edit no file but your proposals file.
- A plugin proposal starts with `Seen in: <scope>: <signal>`, a product scope, not the plugin's own repo (ADR 0047). Without one it goes under `## Backlog`.
- Never read raw transcripts or propose without an evidence row. Before an add read the `process-log.md` removals and refusals and the release notes: a refused or removed idea returns only with new evidence, cited.

## ITER-10 Accepting proposals
roles: manager
topic: iterations

The Manager accepts at most 3 net proposals (adds minus removes; an edit counts 0, removals are free) growing `process.local.md` by at most 1,000 B, logs each in `process-log.md` with bytes before and after, moves the rest under `## Backlog`, retires the Coach.

## ITER-11 Check-in item
roles: manager
topic: iterations

- Send the check-in at the end of each iteration as ONE `squad-inbox add` item (`--kind read`; `--kind answer` when it asks the PO to choose), never as a chat report. Unless a question blocks the squad now, bring it to the next check-in.
- It lists each step the PO must take (clean-up, checklist, open choices, a close that is not routine; a routine close or start is only a notice, [ITER-19]) next to: what has passed, what is next, any task at 3 returns (one budget line), open escalations, proposed role-instruction changes.
- What has passed carries evidence links: per ticket, the path of its `evidence.md` in the scope folder (not a folder), the Dev branch and the passed sha.
- Then copy each answered escalation's outcome into the iteration file and delete its row from `escalations.md`.

## ITER-12 Reset after a check-in
roles: manager
topic: iterations

Reset after each check-in when the scope goes on. Once the PO's decisions are in the iteration file, update your notes and run `squad-respawn $SQUAD_NAME`. The new session opens in a new tab; tell the PO to continue there.

## ITER-13 Coach reads earlier backlogs
roles: process-coach
topic: iterations

Read every `## Backlog` in earlier `*.coach.md` (`scopes/_done/**`, `goals/_done/**`). An item in 2 or more scopes becomes a proposal; cite both files. A plugin item seen again (an earlier `*.coach.md` or `process-log.md` line) cites both.

## ITER-14 Coach proposal form
roles: process-coach
topic: iterations

- Write each process proposal as an overlay operation in `process.local.md` syntax with `upstream: proposed`. A stopgap for a plugin gap ends with the attribute line `until: <ticket>`, after `upstream:`; once the release notes show the ticket landed, propose its removal.
- Skill proposals go under `## Skill proposals`, as in your card; a new skill only if it clears the E6 checks.
- Tool and role-card findings go under `## Plugin proposals`, one item each with its evidence.

## ITER-15 Plugin proposals leave the retro
roles: manager
topic: iterations

At the check-in, each Coach `## Plugin proposals` item and each retro "Plugin follow-ups" item becomes one draft in `$SCOPE_DIR/tasks/` ([FILE-11]); one seen twice is a ticket and its stopgap carries `until: <ticket>`. Where `project.md` names a plugin tracker, file it there. List them in the check-in item.

## ITER-16 Blank retro
roles: manager
topic: iterations

`squad-close --scope` refuses while the last iteration file's `Went well`, `Friction` or `Process changes made` has no text ("none" counts). Fill them. `--force` overrides it and logs the override in that file.

## ITER-17 Away mode
roles: manager, team-lead
topic: iterations

The PO is away while the file `<home>/away` exists (home = your `$SCOPE_DIR`, else `$GOAL_DIR`; present is enough, the content is not read). While away:
- Keep going on every clear point. A question another role can settle goes to its owner; never wait for the PO.
- A question only the PO can settle, that blocks no other ticket, is `squad-inbox park --text "<q>" --blocks "<work>"`; work on the other tickets.
- An "Always goes to PO" item ([WHO-1e], [WHO-1d], [WHO-3b], [WHO-5]) goes to the inbox with `--blocks` naming only the work they hold; all other work goes on. A merge, push or deploy waits for the PO's request in chat ([MRG-1], [ITER-5]).
- Note each decision you made for the PO in the iteration file, one line: what, why.
- When `away` is deleted, write ONE `squad-inbox add --kind read` item: decisions made, parked questions, key decisions waiting.

## ITER-18 Rule experiment
roles: manager, process-coach
topic: iterations

An overlay rule names its metric and baseline (a `squad-usage` or `squad-report` number). The Coach reads the metric at scope close, noting if the rule was in force here and any plugin change meanwhile. No change after 2 scopes: remove the rule (the PO may keep one). A metric met while the plugin changed reads "unproven" and never counts.

## ITER-19 Routine gates
roles: manager
topic: iterations

| Gate | Kind | What happens |
|---|---|---|
| Close a passed scope, 0 open findings | routine | goes ahead, `[info]` notice |
| Start the next scope already in the agreed plan | routine | goes ahead, `[info]` notice |
| Full `--tz` suite on the final sha | ask, non-blocking | asked, work goes on |
| The team, at the start or changed | routine | goes ahead, `[info]` notice |
| The plan, at the start or changed inside the brief and AC | routine | goes ahead, `[info]` notice |
| Merge, push, deploy | always asks | ([MRG-1], [ITER-5]) |
| A scope outside the agreed plan, a goal's split | always asks | the PO's call |
| A product, data or irreversible choice | always asks | the PO's call |

- A routine gate goes ahead. Then send one `squad-inbox add --kind read` (not `answer`) whose verdict line is `[info] <scope> closed; say undo`, `[info] <scope> started; say undo`, `[info] <scope> team: <roles>; say undo` or `[info] <scope> plan: <what changed>; say undo`.
- Undo is yours, on the PO's word "undo" in chat: for a close `mv scopes/_done/<scope> scopes/` and respawn the roles needed; for a start retire the roles and move it back. The notice says what undo does not bring back (`squad-close` removed the worktrees of merged, clean branches).
- Undo of a team change: run the reverse `squad-team` command and respawn as it prints. Undo of a plan change: restore the previous plan from the iteration file.
- Routine means exactly the rows marked routine (ADR 0046). "Close" only when every checker passed every task, the promotion passed ([PROMO-4]) and no open inbox item or finding is left; anything else keeps its check-in ([CLOSE-1]).
- Full-suite ask: the suite owner sends `ASK <task>: full suite? <why>`; you add an `answer` item with no `--blocks` (`--blocks ""`, [ITER-4]). Nothing waits on it: tasks go on and the scope may pass and close. The suite owner runs `--tz` the moment the PO says yes.
- A check-in or merge item carries `[warn] full suite: not answered` in its verdict line while the answer is missing.
- With `away` set nothing here changes ([ITER-17]).
