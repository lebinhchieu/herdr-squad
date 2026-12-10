# 03 Numbered pick lists in squad-start

Status: ready-for-agent
Spec: `.scratch/start-resume/spec.md`
Blocked by: 02
Aim: squad-start lets you pick a squad, then a goal or scope
Estimate: 2h
Depends on: 02
Files: `bin/squad-start`, `bin/squadpick.py` (new), `skills/squad-start/SKILL.md`, `tests/test_squad_start.py`, `tests/test_squadpick.py` (new)

## Problem

Without `--squad`, `squad-start` dies when the repo has several squads, and `--resume` needs a typed name. Chieu wants a numbered list in the terminal: pick a squad, then a goal or a lone scope. It must be fast, so it reads folder names and mtimes only: no herdr, git or inbox call (that is what makes /squads slow).

```diagram pick flow
find squads from the current dir
▼
one squad? use it : list, pick
▼
--resume without name?
▼
list open goals + lone scopes, pick
▼
resume NAME
```

## Change

- New `bin/squadpick.py` (stdlib, no import of `squadboard*`): `find_squads(start_dir)` walks up from the current dir to the first dir with `.claude/squads/<squad>/` (process.md or process.local.md), else the git main repo root as `squad_dir()` does today; `homes(squad)` returns open goals and open lone scopes (a scope with `goal:` is not listed, the goal is) each with kind, name, brief (first line), last touched (newest mtime of the home and its direct files); `render(rows)` and `choose(rows, stream_in, stream_err)` print `  1  goal   squads-ux   2h ago   brief...` on stderr and read a number from stdin.
- `bin/squad-start`: `--resume` takes an optional name (`nargs="?"`). No name: pick the squad (skipped when one, or `--squad`), then the home, then resume it. `squad-start "<text>"` with several squads and no `--squad` and no `SQUAD_DIR`: the squad pick instead of the current die. Stdout stays the JSON line; the list and the prompt go to stderr.
- stdin is not a terminal: no prompt; print the list to stderr and exit 2 `give a name (see the list above)`. Bad number: ask again, 3 times, then exit 2. Empty or `q`: exit 1, nothing started.
- `squad-start --list [--squad S]` prints the numbered squads (or, with `--squad`, the homes) and exits 0, for scripts and the skill.
- `skills/squad-start/SKILL.md`, step 2: use `squad-start --list` to show Chieu the squads when several exist, instead of "ask".
- Chieu's /squads uses the full facts; this list deliberately shows fewer.

## AC

- AC1: `find_squads` from a nested subdir of a scratch repo returns the squads of the nearest `.claude/squads`; from outside any repo it returns none and `squad-start` says so.
- AC2: two squads, no `--squad`: the list shows both numbered; the answer `2` starts the second squad's work (text start). One squad: no list. `--squad S`: no list.
- AC3: `--resume` with no name: squad pick (when several), then a list of open goals and lone scopes with kind, name and age; a scope inside a goal is not a row; answering `1` runs resume of that name (stub `squad-spawn`).
- AC4: stdin not a terminal: list on stderr, exit 2, nothing started. `q`: exit 1. Three bad answers: exit 2.
- AC5: speed: with `subprocess.run` and `herdr` patched to raise, the list and pick still work (no subprocess in `squadpick.py`; `grep -n 'subprocess\|squadboard' bin/squadpick.py` has no hit). On a scratch squad of 80 scopes the list renders in under 100 ms (quote the measured time).
- AC6: stdout of a successful start is still exactly the one JSON line.
- AC7: `squad-start --list` output and the skill text agree; `tests/test_instructions.py` passes.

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
