# 02 Deliver process skills with --add-dir at spawn

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §5, §6; `$SCOPE_DIR/architecture.md` §2
Blocked by: 01
Aim: A spawned role gets its process skills on both start paths
Estimate: 2h
Depends on: 01
Files: `bin/squad-spawn`, `tests/test_squad_spawn.py` (stub `claude` / herdr harness; one fixture skill under a temp squad)

## Problem

`roles/<agent>.skills` holds only the user's lean skills and is built on the lean path only, so `SQUAD_SPAWN_USER_CONFIG=1` passes no `--add-dir`.

```diagram
compose rules
▼
seam --dry-run (refusal point)
▼
worktree, settings, label
▼
live-name check
▼
rm -rf, seam writes, lean skills copied
▼
claude --add-dir roles/<agent>.skills
```

## Change

- `bin/squad-spawn` calls `squad-process skills <role> ... --out roles/<agent>.skills/.claude/skills`. All selection and copy stays in Python.
- First call: `--dry-run`, right after compose, composed and legacy modes.
- Folder `roles/<agent>.skills`: `rm -rf` on both paths. `mkdir` and the seam write run on the lean path, or when the dry-run `total` line shows a skill. Seam first, then the lean `cp -RL` loop.
- Build the folder after the live-name check (today it is built before it, so a refused spawn rewrites a live agent's folder).
- A lean skill with a delivered skill's name is skipped with one warning.
- Warn per delivered name that also exists in `<cwd>/.claude/skills/`, or on the user-config path in `<config dir>/skills/`.
- Spawn `--dry-run` prints `would deliver skills: <names>` and writes nothing. If the runtime is not materialised, preview from the running plugin root, as `tpl_root` does.
- Seam output goes to stderr, as compose does. Each warning prints once per spawn: show the `--dry-run` call's warnings, and show the write call's stderr only when it fails.

Touched: `bin/squad-spawn`, `tests/test_squad_spawn.py` (stub `claude` / herdr harness; one fixture skill under a temp squad).

## AC

- AC1: lean path: `roles/<agent>.skills/.claude/skills/` holds exactly the delivered set plus the lean skills, and the start line has `--add-dir`. The delivered set includes one plugin-set skill placed in the pinned runtime.
- AC2: `SQUAD_SPAWN_USER_CONFIG=1`, one skill delivered: exactly the delivered set, `--add-dir` passed, `--setting-sources` not.
- AC3: same path, nothing delivered: no `--add-dir`, no folder from an earlier spawn remains. `test_user_config_env_restores_the_old_start` keeps passing.
- AC4: a pinned runtime without `templates/squad/skills/`: spawn exits 0, delivers nothing, warns once per spawn (across the dry-run and write calls) when the squad folder holds a skill.
- AC5: a second spawn removes a skill that no longer matches the role.
- AC6: each name clash prints one warning naming the skill and the spawn goes on: lean skill against delivered (the lean one is skipped); `<cwd>/.claude/skills` (both paths); `<config dir>/skills` (user-config path only).
- AC7: spawn `--dry-run` lists the names and creates no file, also before the pinned runtime is materialised (names from the running plugin, no old-pin warning).
- AC8 (QA blackbox, live, scratch squad): with `<squad>/skills/sq-probe`, a role in `squad-roles` lists and invokes `sq-probe`; a role outside it does not list it. `claude -p` on the folder spawn built is enough.
- AC9 (QA blackbox): which skill wins on the user-config path against a personal skill of the same name. This writes a temporary probe into Chieu's skills folder, so ask the Manager first; with no yes, report it as unverified.
- AC10: a spawn refused because the name is live leaves `roles/<agent>.skills/` unchanged.

Technical:
- T1: conforms to `architecture.md`; C1 (nothing before a refusal: no worktree, label, herdr call), C2, C3.
- T2: touched tests and `grep -rl 'squad-spawn' tests/` hits pass. Run `test_squad_watchdog.py` through `python3 -m unittest discover -s tests -p test_squad_watchdog.py` (it has no `main`).
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
