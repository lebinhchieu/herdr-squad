# 01 Respawn starts the new session on a chosen account

Status: wontfix
Blocked by: none
Aim: Respawn starts the new session on a chosen account
Estimate: 1h 30m
Depends on: none

Kept as a safety net (Chieu, E2 (b), 2026-12-11): design section 1's alternative; its ADR amends 0012. Build off main alongside 02.
Files: `bin/squad-spawn`, `templates/squad/settings/token-coach.json`, `tests/test_squad_spawn.py`, `tests/squadtest.py`, `.claude-plugin/plugin.json`, `skills/squad-process-update/changelog.md`
Not touched: `bin/squad-respawn` (passes through).
Harness: `tests/test_squad_spawn.py` with `fake_herdr`; a temp `HOME` holding stub `.claude-accounts/bin/cdefault` and `lib.sh`.

## Technical AC
- T1 The account step runs only when: not Windows/Git Bash, `HERDR_WORKSPACE_ID` non-empty, `~/.claude-accounts/bin/cdefault` executable, `SQUAD_SPAWN_ACCOUNT` != `off`. Otherwise no `herdr pane run` for it and the env is untouched.
- T2 Default 1 types exactly `unset CLAUDE_CONFIG_DIR`; 2 and 3 type exactly `export CLAUDE_CONFIG_DIR="$HOME/.claude-N"`; the line reaches the new pane after `tab create` and before `agent start`. Output other than `1|2|3` (or a failing `cdefault`) warns, types nothing, spawn goes on.
- T3 For 2 and 3, `link_shared N` runs in a subshell; its failure warns and the spawn goes on.
- T4 `squad-spawn` uses the target account's config dir for user settings, skills and MCP `.claude.json` even when its own env names another account.
- T5 `--dry-run` prints the line it would type and writes nothing (no link_shared).
- T6 `clean_env` sets `SQUAD_SPAWN_ACCOUNT=off`; a test run never reads or writes the real `~/.claude-accounts`.
- T7 `token-coach.json` allows `Bash(squad-respawn:*)`.
- T8 Version: `.claude-plugin/plugin.json` is 0.11.11 and the changelog has its block (next number after v42); `grep -c '"0\.11\.10"' .claude-plugin/plugin.json` prints 0. If main moved past 0.11.10, take the next one.
- T9 Tests: the files above, `grep -rl` hits over `tests/` for what changed, plus `tests/test_templates.py`, `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` (SQ-10); quoted in `## Behaviour`.

Tests use a temp `HOME` and never reach the real `~/.claude-N` or `~/.claude-accounts` (`link_shared` removes folders).

## Comments
- 2026-12-11: dropped (Chieu). The `~/.bashrc` `cdefault` line is the requirement instead (ticket 02 docs).
