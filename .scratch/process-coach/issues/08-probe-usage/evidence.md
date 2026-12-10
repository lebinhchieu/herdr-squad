# 08 Probe sessions in squad-usage

No code changed (AC3). `bin/squad-usage` is unchanged.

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
