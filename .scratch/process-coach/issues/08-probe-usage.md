# 08 Probe sessions are missing from squad-usage

Status: needs-triage
Hold: the Manager holds this ticket until Chieu answers.
Blocked by: 06
Aim: Probe cost shows in the scope's usage
Estimate: 2h
Depends on: 06

## Problem

The Coach found probe sessions absent from `squad-usage`; the table lists only the scope's `roster.md` rows and `spawn` events.

## Change

- Reproduce first (AC1). Candidates: a not-ready start never recorded (06 covers it); a probe in a scratch squad (its row is in that squad's roster, as in the pilot); a plain `claude` run outside `squad-spawn`.
- Fix in `bin/squad-usage` only if it can see the session without reading other squads' transcripts; else report and propose the rule or tool change. Time box 2h.

## AC

Business (`tasks/ba-ac.md`): F5. Setup: `SQUAD_DIR=<probe project>/.claude/squads/probe SCOPE_DIR=$SQUAD_DIR/scopes/s squad-usage`; a row shows the agent name and a context figure.
- AC1: on 01's sha, `evidence.md` shows one real probe (06's may be reused) that is missing or present under that setup, and the cause.
- AC2: if code changed: that kind of probe appears as a row (one test with a usage fixture in `test_squad_usage`); `test_squad_usage` hits, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass.
- AC3: if no code changed: the report is in `evidence.md` and a copy in `$SCOPE_DIR/evidence/08/` (REV-15).

## Comments
