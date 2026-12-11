# 08 Probe sessions in squad-usage

No code changed (AC3). `bin/squad-usage` is unchanged.
sha: 4556eb6
## Behaviour

AC1, on base `d416db2` (01's code). Real probe: transcript `3d1344fc-4d56-4201-aabc-dde0a987d14c` (agent `probe-ctl-4`, 66 lines, a real `squad-spawn` probe from the rules-to-skills scope, kept under `~/.claude/projects/`). Its scratch squad is gone, so a scratch squad was rebuilt with one roster row carrying that session id.

Setup: `SQUAD_DIR=$S SCOPE_DIR=$S/scopes/s squad-usage`

Present (row has a Session id):

    agent        model/effort              turns  peak ctx  ...  line  sessions
    probe-ctl-4  claude-sonnet-5-5/medium  3      23k       ...  600k  1

Missing (row has no Session id): `no session ids in roster.md`, exit 1.

Cause: `squad-usage` lists a roster row only when the row holds a Session id, and finds the transcript by id under all of `~/.claude/projects`. A probe started by `squad-spawn` in a scratch squad gets its id written by `squad-spawn` (`--set-session`) into that squad's roster, so it shows when `SQUAD_DIR`/`SCOPE_DIR` point at the scratch squad (F5 met). Probe cost is absent from the real scope's table only because:
1. the probe's row is in the scratch squad's roster, not the scope's (by design; the scope's table is its own roster);
2. a plain `claude` run outside `squad-spawn` has no roster row at all;
3. a not-ready start records no usable session (06).

No fix in `bin/squad-usage`: seeing cases 1 and 2 would mean scanning other squads' or all transcripts, which `agent_sessions` avoids on purpose. Proposal (rule/tool, not built): a probe's cost is read with the scratch squad's own `SQUAD_DIR`/`SCOPE_DIR` as above and quoted in the ticket's evidence.

## Changelog lines

None (no code change).

## QA whitebox review

### QA whitebox: ticket 08 (probe sessions missing from squad-usage)

Sha `4556eb6` (base `d416db2`). Detached worktree. **Verdict: PASS**.

#### Checks
| AC | Result |
|---|---|
| AC1 | I rebuilt the scratch squad and ran the real probe transcript `3d1344fc-...` (66 lines, under `~/.claude-2/projects/`, agent `probe-ctl-4`). Roster row with the session id: `SQUAD_DIR=<sq> SCOPE_DIR=<sq>/scopes/s squad-usage` prints the row (sonnet-5-5/medium, 3 turns, peak 23k). Same row without the id: `no session ids in roster.md`, exit 1. Same as the evidence |
| Cause | Code read: `bin/squad-usage` lists rows with a session id; `squadtranscript.agent_sessions` reads only the roster's project dir and the agent's worktree dirs, never another squad's (lines 45-59). `squad-spawn` writes the id with `--set-session` into the roster of the squad it runs in. So the three reasons in the evidence hold |
| AC2 | Not applicable: `git diff d416db2 4556eb6 -- bin tests` is empty |
| AC3 | The report is in `evidence.md`; `evidence/08/evidence.md` is byte for byte the same (`diff` clean). `## Changelog lines` says none |

#### Follow-ups (not blocking)
1. The proposal ("read a probe's cost with the scratch squad's own `SQUAD_DIR` and `SCOPE_DIR`, quote it in the ticket's evidence") is not written as a rule or ticket anywhere. The Team Lead or Manager may want it in the backlog (a rule line or a `squad-usage` note) at promotion.

## QA blackbox review

### QA blackbox, ticket 08, sha 4556eb6: PASS

No code changed (report only). Setup: my scratch squad `s` with a copy of the Developer's probe (real `squad-spawn` transcript `3d1344fc-...`, agent probe-ctl-4) in the roster of scope `s2`; `SQUAD_DIR=<squad> SCOPE_DIR=<squad>/scopes/s2 squad-usage` run from the branch's `bin/`. No UI, no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| F5: probe row with agent name and context figure | live | roster row `probe-ctl-4` with that session id, then `squad-usage` with the scratch squad's own SQUAD_DIR/SCOPE_DIR | one row: `probe-ctl-4  claude-sonnet-5-5/medium  3 turns  peak ctx 23k  last ctx 23k  line 600k  sessions 1`, exit 0 | pass |
| F5 cause, missing case | live | same row with the Session cell empty | `no session ids in roster.md`, exit 1 (matches the report) | pass |
| Probe stopped at the trust dialog (my 06 stub/real rows) | live | `squad-usage` on scope `sc` with rows for sessions that never ran | each agent listed with `no transcript` and a note that no other sessions were scanned; no context figure, which is honest (the session never ran) | info |
| AC3 report | shot | evidence.md in the branch and the copy `evidence/08/evidence.md` | identical; names the probe, the setup, present/missing and the cause (rows are per roster; no cross-squad scan) | pass |
| AC1/AC2 | not mine | | QA whitebox | n/a |

#### Follow-ups (not FAIL)
- A probe blocked at the trust dialog has a roster row but no transcript, so `squad-usage` shows `no transcript` and no context figure. Expected; the report could say so.
