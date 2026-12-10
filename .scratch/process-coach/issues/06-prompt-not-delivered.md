# 06 First prompt lost without a word

Status: needs-triage
Blocked by: 05
Aim: A lost first prompt is delivered or announced
Estimate: 3h
Depends on: 05

## Problem

In the pilot, `--prompt` never reached 3 probe sessions, and probe runs stopped at the folder trust prompt (every probe worktree is a new path). Today `squad-spawn` types the prompt even when the agent is `blocked` on a dialog, then leaves `started` null with no warning and no marker.

| Suspect | Today |
|---|---|
| 1. trust dialog (`blocked`) | prompt typed into it, silent |
| 2. `agent_not_ready` at start | exits before session record and prompt |

```diagram
prompt not in the session
▼
"started": false in the JSON
▼
stderr warning naming the agent
▼
roles/<name>.unsent
```

## Change

- Reproduce first (AC1), with the pilot's form: `env -u SQUAD_DIR -u SCOPE_DIR -u GOAL_DIR -u SQUAD_NAME -u SQUAD_ROLE -u SQUAD_SCOPE <bin>/squad-spawn dev probe-<n> --squad probe --scope s --repo $TMPDIR/probe/fixture --prompt "<text>"`, lean and with `SQUAD_SPAWN_USER_CONFIG=1`, plus `squad-respawn`. Design the fix from what it shows.
- Start failure (`bin/squad-spawn`): when `herdr agent get` finds the agent, continue the normal path (roster row, ready wait, prompt, marker); else exit 1 and say the prompt was not sent.
- Blocked on a dialog: do not type the prompt (today it is typed), no Enter; `started` false, warning and marker.
- When nothing was typed, the marker says so and `bin/squad-watchdog` must not suggest `send-keys Enter` (Enter would answer the dialog); it names `herdr agent read` and `herdr agent prompt`.

## AC

Business (`tasks/ba-ac.md`): F2.
- AC1: on 01's sha: the pilot form run on a fresh, untrusted worktree path; herdr's real output quoted twice (REV-4), where typed text lands in the trust dialog (can it pick an option?), and the cause or "not reproduced" in `evidence.md`.
- AC2: stub herdr, `agent start` fails `agent_not_ready`, `agent get` finds the agent: prompt sent once, roster holds the session id.
- AC3: agent `blocked` (after a good or a failed start): no `agent prompt`, nothing typed, no Enter, `started` false, warning, marker; the watchdog message for that marker has no `send-keys`.
- AC4: no agent found: exit 1, stderr says the prompt was not sent.
- AC5: `test_squad_spawn`, `test_squad_respawn`, `test_squad_watchdog`, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass; `evidence.md` has `## Changelog lines`.

## Comments
