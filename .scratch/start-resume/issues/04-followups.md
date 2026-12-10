# 04 Follow-ups of 01 to 03

Status: ready-for-agent
Spec: `.scratch/start-resume/spec.md`
Blocked by: 03
Aim: Resume text never blocks, and stale text names the new flags
Estimate: 1h
Depends on: 03
Files: `bin/squadcommands.py`, `bin/squad-watchdog` (docstring line 12 only), `bin/squad-spawn` (comment at line 706 only), `docs/adr/0026-squads-pane-lists-every-home.md`, `README.md`, `templates/squad/process/starting.md`, `tests/test_squadcommands.py`, `hooks/squads/fixtures/tree.json`, `hooks/squads/fixtures/tree-herdr-down.json` (only the resume-session text lines)

## Problem

Findings of the reviews of 01 to 03 that the Manager accepted as work. The pasted `claude --resume` text starts with `squad-watchdog ensure ... && `, so a missing `squad-watchdog` or a failing `ensure` stops the resume Chieu asked for. Several texts still say the old thing.

## Change

- `_resume_text`: join the watchdog `ensure` and the rest with `; ` instead of `&& ` (the resume must not depend on the watchdog). Regenerate the two fixtures with `tests/test_squadtree.py --regen` and keep only those text lines (Manager's earlier ruling holds).
- Fix the stale text, one line each: `bin/squad-watchdog` docstring line 12 and the comment at `bin/squad-spawn:706` (a manual resume also starts it, ADR 0039); ADR 0026 line 24 (the `ensure` prefix, pointing to 0039); `README.md` and `templates/squad/process/starting.md` (`--resume` with no name, `--list`, `--lazy`). Text only, no behaviour change in `bin/squad-spawn` or `bin/squad-watchdog`.
- No changelog entry: squads-pane 03 writes one for the whole goal.

## AC

- AC1: the `resume-session` text starts with `squad-watchdog ensure --home <home>; ` (a `;`, no `&&` between the ensure and the rest); `tests/test_squadcommands.py` asserts it and the fixtures match; `git diff --stat` shows only the two resume-session text lines changed under `hooks/`.
- AC2: on base the stale text reads `not\nat `squad-start`` (watchdog docstring lines 12-13) and `starts with the first non-Manager agent` (squad-spawn:706), so the old grep never hit. Now: `grep -n 0039 bin/squad-watchdog bin/squad-spawn` hits both files; those two files differ from the base only in comment or docstring lines (`git diff -U0` quoted).
- AC3: `grep -n "ensure" docs/adr/0026-squads-pane-lists-every-home.md` has a hit naming 0039; `grep -n -e '--list' -e '--lazy' README.md templates/squad/process/starting.md` hits both files.
- AC4: `tests/test_instructions.py`, `tests/test_templates.py` and every `grep -rl 'starting.md\|squad-start' tests/` hit pass; `tests/test_windows_safe.py` and `tests/test_utf8_helpers.py` pass. Quote them in `## Behaviour`.
- AC5: no QA is on the team: `evidence.md` has `## Behaviour` and `## Review`; the HANDIN evidence check exits 0.

## Team Lead additions
- Start (SQ-27): read this ticket and its `Files:` line (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead.
- Team: Team Lead only, no QA. Your `## Behaviour` and `## Review` are the checks. Run `squad-usage` in the same command as each `git commit`. Evidence goes to `.scratch/start-resume/issues/04-followups/`. Also copy this ticket to `.scratch/start-resume/issues/04-followups.md`.
- Evidence (SQ-26): no integration or UI task. Stacked on 03: HANDIN quotes `git merge-base --is-ancestor f438db2 HEAD` (exit 0). `squad-evidence check` exits 0 before HANDIN.
- Base dry-run (SQ-15, Team Lead, base f438db2): AC1 text on base still has `&& ` (squadcommands.py:61); AC3 greps have no hit on base (README, starting.md, ADR 0026); AC2's original grep matched nothing, so it was rewritten above (Manager told in STATUS 04).
- Wording fix for AC1: the `ensure` text is `squad-watchdog ensure --home <home>; ` so a failing ensure does not stop the resume.

## Comments
