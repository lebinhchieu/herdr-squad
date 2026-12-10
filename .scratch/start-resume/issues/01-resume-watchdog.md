# 01 A manual resume starts the watchdog

Status: ready-for-agent
Spec: `.scratch/start-resume/spec.md`
Blocked by: none
Aim: A manual resume starts the watchdog if none runs
Estimate: 1h 30m
Depends on: none
Files: `bin/squad-start`, `bin/squadcommands.py`, `tests/test_squad_start.py`, `tests/test_squadcommands.py`, `docs/adr/0039-manual-resume-starts-watchdog.md`

## Problem

`squad-start --resume` starts a Manager and no watchdog; the watchdog starts only at the next non-Manager `squad-spawn`. A resumed Manager that finds the team idle waits with no watchdog to wake it. An automatic respawn must stay as it is: the watchdog that asked for it is already running.

```diagram who starts the watchdog
squad-start --resume   ──> start (new)
squad-respawn / watchdog ─> never
claude --resume text   ──> ensure (new)
```

## Change

- In `resume()` of `bin/squad-start`, after the Manager spawn succeeds, call `start_watchdog(target, manager)` unless `watchdog_alive(target)`. The helper already checks the heartbeat and `SQUAD_WATCHDOG=off`; reuse it, do not copy it. Goal home: no Team Lead argument. A failure only warns.
- `--dry-run` also prints `would start the watchdog unless one is alive`.
- Amend the docstring line "No watchdog starts here" of `bin/squad-start` (and the `resume` paragraph) to say a manual resume starts it.
- `_resume_text` in `bin/squadcommands.py` (the copied `claude --resume ...` text) begins with `squad-watchdog ensure --home <home> && ` so a manual resume by that route also has a watchdog. `ensure` is already a no-op while the heartbeat is fresh.
- New `docs/adr/0039-manual-resume-starts-watchdog.md` (same format as 0037): it amends 0022 and 0037 ("`squad-spawn` starts it again"): a manual resume starts it too, an automatic respawn never does. Status: accepted (Chieu, 2026-12-10).

## AC

- AC1: `squad-start --resume <scope>` and `--resume <goal>` with no fresh heartbeat: the fake herdr log shows the watchdog tab created and run, with that home. Test for both kinds.
- AC2: with a fresh `watchdog.state.json` beat in the home: no tab, no process started.
- AC3: `SQUAD_WATCHDOG=off`: none started. A herdr failure while starting: exit 0, the JSON line unchanged, a warning on stderr.
- AC4: `--resume NAME --dry-run` prints the new line and starts nothing.
- AC5: `squad-respawn` and `squad-watchdog` are unchanged: `grep -n 'start_watchdog' bin/squad-respawn` has no hit and the existing respawn and watchdog tests pass.
- AC6: the `resume-session` command text starts with `squad-watchdog ensure --home <home> && `; `tests/test_squadcommands.py` goldens are updated to match and only for that.
- AC7: `docs/adr/0039-*.md` exists, names 0022 and 0037, and the docstring no longer says "No watchdog starts here" for a resume.

Technical:
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass. Run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` (SQ-10) and quote the result in `## Behaviour`. No test newly skipped. No full suite: it is asked later through the Manager.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` (a real run of the changed command, output quoted) and `## Review` (your own check of each AC and of the diff). The HANDIN evidence check must exit 0.
- T3: write tests only for these AC; extend an existing test file before adding a new one.

## Team Lead additions
- Start (SQ-27): read this ticket and its `Files:` line (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead.
- First task of the scope (FILE-11): also commit the drafts in `$SCOPE_DIR/tasks/` to `.scratch/start-resume/`: `spec.md` and `issues/01-resume-watchdog.md`, `02-resume-lazy.md`, `03-pick-lists.md` (copy at their current content, same file names).
- Team: Team Lead only, no QA. Your `## Behaviour` and `## Review` are the checks. Run `squad-usage` in the same command as each `git commit`.
- Evidence (SQ-26): no integration or UI task. Stacked branch: HANDIN quotes `git merge-base --is-ancestor <previous passed sha> HEAD` (exit 0). `squad-evidence check` exits 0 before HANDIN.
- Base dry-run (SQ-15, Team Lead, 2026-12-10): the greps and test files named in the AC exist on base; `grep -n start_watchdog bin/squad-respawn` has no hit.

## Comments
