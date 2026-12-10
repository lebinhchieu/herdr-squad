# 02 squad-start --resume --lazy and a Resume lazy command

Status: ready-for-agent
Spec: `.scratch/start-resume/spec.md`
Blocked by: 01
Aim: Resume can start the Manager lazily, from the CLI and /squads
Estimate: 1h
Depends on: 01
Files: `bin/squad-start`, `bin/squadcommands.py`, `tests/test_squad_start.py`, `tests/test_squadcommands.py`

## Problem

`squad-respawn --lazy` starts a session and sends nothing, so it costs no tokens until a message arrives. `squad-start --resume` always sends the RESPAWN prompt, and /squads has no lazy resume.

| Command | Prompt sent | Where |
|---|---|---|
| `squad-respawn --lazy` | none | CLI |
| `squad-start --resume` | yes | CLI, /squads |
| `squad-start --resume --lazy` | none (new) | CLI, /squads (new row) |

## Change

- `--lazy` flag on `bin/squad-start`, valid only with `--resume` (otherwise exit 2 with a message). `resume()` then calls `squad-spawn manager ... --lazy` with no `--prompt` (squad-spawn refuses both). The recorded model and effort carry over as today. The watchdog from 01 starts the same way.
- `squad-spawn --lazy` writes `roles/<manager>.lazy`; `bin/squad-lazy-hook` already briefs the session on its first message. Check that it works for a Manager of a goal and of a scope and fix only what fails.
- `bin/squadcommands.py`: a `resume-lazy` row "Resume lazy" right after `resume`: text `squad-start --resume <name> --squad <squad> --lazy`, `kinds` goal and scope, status open, `changes` starts, same readiness as `resume` (wait while agents work), `when` "Start the Manager with no prompt; it reads its notes on your first message."
- If a test in `hooks/squads/` lists every command id from a fixture, add only the one `resume-lazy` entry to that fixture and name it in `## Review`. No other change under `hooks/squads/` (that folder is squads-pane's).
- Document `--lazy` in the `bin/squad-start` docstring and in `skills/squad-start/SKILL.md`.

## AC

- AC1: `squad-start --resume <name> --lazy` (scope and goal): `squad-spawn` is called with `--lazy` and without `--prompt`; the JSON line is as before; `roles/<manager>.lazy` holds the session id in the stub run.
- AC2: `squad-start "text" --lazy` and `--in-goal ... --lazy` exit 2.
- AC3: `--resume --lazy --dry-run` prints `would run: ... --lazy` and no prompt.
- AC4: `/squads` data: every open goal and scope has a `resume-lazy` command with the text above; `tests/test_squadcommands.py` covers it, including `wait` when agents work.
- AC5: a lazily resumed Manager gets "read your notes" on its first message (`squad-lazy-hook` with the marker; test or quoted run).
- AC6: the `--lazy` line is in the docstring and in the skill.

Technical:
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass. Run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` (SQ-10) and quote the result in `## Behaviour`. No test newly skipped. No full suite: it is asked later through the Manager.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` (a real run of the changed command, output quoted) and `## Review` (your own check of each AC and of the diff). The HANDIN evidence check must exit 0.
- T3: write tests only for these AC; extend an existing test file before adding a new one.

## Team Lead additions
- Start (SQ-27): read this ticket and its `Files:` line (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead.
- Team: Team Lead only, no QA. Your `## Behaviour` and `## Review` are the checks. Run `squad-usage` in the same command as each `git commit`.
- Evidence (SQ-26): no integration or UI task. Stacked branch: HANDIN quotes `git merge-base --is-ancestor <previous passed sha> HEAD` (exit 0). `squad-evidence check` exits 0 before HANDIN.
- Base dry-run (SQ-15, Team Lead, 2026-12-10): the greps and test files named in the AC exist on base; `grep -n start_watchdog bin/squad-respawn` has no hit.

## Comments
