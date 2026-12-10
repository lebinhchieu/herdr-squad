# 01 Respawn starts the new session on a chosen account

Status: needs-info
Blocked by: none
Aim: Respawn starts the new session on a chosen account
Estimate: 1h 30m
Depends on: none

**Tech Lead: drop this ticket** (design section 1): a respawned pane already starts on the workspace default through the shell rc. Nothing to build unless Chieu wants the safety net in the plugin; then the lines below apply and its ADR amends 0012.
Files: `bin/squad-spawn`, `templates/squad/settings/token-coach.json`, `tests/test_squad_spawn.py`, `tests/squadtest.py`, `.claude-plugin/plugin.json`, `skills/squad-process-update/changelog.md`
Not touched: `bin/squad-respawn` (passes through).
Harness: `tests/test_squad_spawn.py` with `fake_herdr`; a temp `HOME` holding stub `.claude-accounts/bin/cdefault` and `lib.sh`.

## Technical AC (only if kept)
- T1 The account step runs only when: not Windows/Git Bash, `HERDR_WORKSPACE_ID` non-empty, `~/.claude-accounts/bin/cdefault` executable, `SQUAD_SPAWN_ACCOUNT` != `off`. Otherwise no `herdr pane run` for it and the env is untouched.
- T2 Default 1 types exactly `unset CLAUDE_CONFIG_DIR`; 2 and 3 type exactly `export CLAUDE_CONFIG_DIR="$HOME/.claude-N"`; the line reaches the new pane after `tab create` and before `agent start`. Output other than `1|2|3` (or a failing `cdefault`) warns, types nothing, spawn goes on.
- T3 For 2 and 3, `link_shared N` runs in a subshell; its failure warns and the spawn goes on.
- T4 `squad-spawn` uses the target account's config dir for user settings, skills and MCP `.claude.json` even when its own env names another account.
- T5 `--dry-run` prints the line it would type and writes nothing (no link_shared).
- T6 `clean_env` sets `SQUAD_SPAWN_ACCOUNT=off`; a test run never reads or writes the real `~/.claude-accounts`.
- T7 `token-coach.json` allows `Bash(squad-respawn:*)`.
- T8 Version: `.claude-plugin/plugin.json` is 0.11.11 and the changelog has its block (next number after v42); `grep -c '"0\.11\.10"' .claude-plugin/plugin.json` prints 0. If main moved past 0.11.10, take the next one.
- T9 Tests: the files above, `grep -rl` hits over `tests/` for what changed, plus `tests/test_templates.py`, `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` (SQ-10); quoted in `## Behaviour`.
- This task's Developer also commits the tickets to `.scratch/autoswitch-respawn/issues/`.
