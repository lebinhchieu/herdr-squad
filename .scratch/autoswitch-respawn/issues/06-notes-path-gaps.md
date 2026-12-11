# 06 Three gaps in the account switch by notes

Status: needs-triage
Blocked by: none (do it after one real account switch has been watched)
Aim: Close three gaps in the account switch by notes
Estimate: 1h 30m
Depends on: 02

Source: ticket 02 evidence, `## Review` finding 4 and its Follow-ups (0ce844b). Found by review, not seen live.

## Problem
Three cases in `cautoswitch` leave a squad agent on the old account longer than needed, or resume an empty session.

| # | When | What happens now |
|---|---|---|
| 1 | herdr cannot give the pane's state, or the ask fails | the pane backs off and is not resumed until its account is at 100% |
| 2 | two asked agents stay `working` | they hold both `MAX_INFLIGHT` slots, so the resume of a pane on a full account waits |
| 3 | a `--lazy` respawn lands on the wrong account | the new session has no turn yet; the fallback resume may find no conversation (not verified) |

## Change
To settle at triage, after watching a real switch. Starting points:
1. After a few failed asks in a row, fall back to a `cswitch` resume.
2. Do not count open asks against the slots a full account's resume needs.
3. Check first whether the resume fails on a session with no turn; if so, respawn lazily again instead.

## AC
- AC1 to AC3: one per row above, written at triage, as cases in `tests/test_ca_autoswitch.py`.

Files: `tools/claude-accounts/bin/cautoswitch`, `tools/claude-accounts/HANDOFF.md`, `tests/test_ca_autoswitch.py`.

## Comments
