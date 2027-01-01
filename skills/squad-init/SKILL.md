---
name: squad-init
description: Set up a squad in the current project - creates the standing squad folder under .claude/squads/ from templates, fills the project source map, asks what each role keeps (lean.json), and tunes per-role permissions. Use when the user asks to set up, initialise or prepare a squad for a project or module.
disable-model-invocation: true
---

# Set up a squad in this project

**Result: a standing `.claude/squads/<squad>/` folder (how the team works, where the project's truth lives) with empty `scopes/` and `goals/`.** Work is not planned here: every task or goal the PO brings later gets its own scope or goal folder and a fresh Manager from `/squad:squad-start`. A project can hold several squads, for example one per module. Ask the user only what you can't find in the repo.

## 1. Scaffold the squad

- Project root = `git rev-parse --show-toplevel` (or the directory the user names).
- Squad name = the name the user gives, else ask for one (short, lowercase, e.g. `billing`). It becomes part of every agent name, which herdr limits to 32 characters, so keep it under 10.
- If `<root>/.claude/squads/<squad>/` already exists, stop and ask whether to refresh only the missing files. Never touch its `scopes/` or `goals/`. If it has a `process.md` and no `process.local.md`, it is an old squad: stop and tell the user that scaffold only makes new composed squads.
- Run `${CLAUDE_PLUGIN_ROOT}/bin/squad-process scaffold --squad-dir <root>/.claude/squads/<squad>`. It creates `process.local.md` (empty, header only: the squad's changes to the plugin's rules), `plugin.pin` (the running plugin), `settings/<role>.local.json`, `project.md`, `process-log.md`, `skills/README.md` (where the squad's own process skills go) and the empty `scopes/` and `goals/`. It never copies `process.md` or a full settings file: the rules and settings come from the pinned plugin. The `scopes/` folder marks a squad as per-scope. The pin comes from the git checkout or the installed cache by itself; `--new-pin "<version> <sha>"` is the manual fallback only, if scaffold stops with `cannot pin the running plugin`.
- Check it: `squad-process lint --squad-dir <squad>` must pass.

## 2. Fill `<squad>/project.md`

Read the project's CLAUDE.md files, README, docs folders and repo layout. Fill every row of the source map with real paths. For each row you can't find, ask the user one batched question. This file is a map into the project's own docs, not a copy of them, so the project stays the single home of domain knowledge. Pay attention to:
- **Project instructions file:** the file teammates without the squad follow; ask the user which it is if none is found.
- **Outside decision makers** and where their questions must go (an open-points file, never a person).
- **Code repos** (submodules count: Developers get a worktree per repo).
- **Test, lint and done rules** from the repo's own instructions; quote the commands exactly.
- **Where lasting decisions and glossary changes go**, and any rule about editing those files (some projects require a skill for instruction files). The promotion task at a scope's end follows it.
- **How QA blackbox reaches the running app** (dev server URL, login, Playwright location).

## 3. Ask what the roles keep (`<squad>/settings/lean.json`)

A spawned role starts lean: only what `lean.json` lists. Every new squad asks the user for it; never write it unasked, and never copy another squad's without saying so. If the file already exists, show it and ask before changing it.

1. Find what this account can offer. Read names only: server definitions can hold tokens.
   - skills: `ls "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"`
   - plugins: `jq -r '.enabledPlugins // {} | to_entries[] | select(.value) | .key' "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"`
   - MCP servers: `jq -r '.mcpServers // {} | keys[]'` on `${CLAUDE_CONFIG_DIR:-$HOME}/.claude.json` and on `<root>/.mcp.json`
   - claude.ai connectors: the `claude.ai <name>: ... Connected` lines of `claude mcp list`, named without `claude.ai `. Call none of their tools.
2. Show the user that list and a proposed file: one set for all other roles, and a `manager` block with only what differs for the Manager. Base the proposal on `project.md` (for example the issue tracker's server) and keep it small: each item costs tokens on every request.
3. Say these with the proposal:
   - A key in `manager` replaces the top-level list for the Manager, so it must list everything the Manager needs under that key.
   - A connector is read only. `open_tools` opens more, one tool name at a time: `"open_tools": {"Microsoft 365": ["outlook_create_draft"]}`.
   - `claude_md` (default `true`) gives the roles the user's own `CLAUDE.md`.
4. Ask the user to accept or change it, wait for the answer, then write the file. Shape:

   ```json
   {
     "skills": ["playwright-cli", "claude-accounts"],
     "plugins": [],
     "mcp": [],
     "claude_md": true,
     "manager": { "plugins": ["reply-style"], "connectors": ["Microsoft 365"] }
   }
   ```

5. Check it: `jq empty`, then `squad-process lint --squad-dir <squad>` must still pass. `squad-spawn --help` describes every key.

## 4. Tune `<squad>/settings/<role>.local.json`

Each file holds only this squad's difference from the plugin's template (`squad-process` merges the two when it spawns a role).
- **Every role:** add the project's exact test and lint commands from `project.md` as `"permissions": {"allow": ["Bash(<command>:*)"]}`. A local file can add an `allow` or `deny` entry, never remove a template entry.
- Validate each file with `jq empty`.

## 5. Worktrees

Make sure `.worktrees/` is git-ignored at the project root (Developers get `<root>/.worktrees/<squad>/<scope>/<agent>`). Tell the user if you added it.

## 6. Defaults

The plugin's rules (Defaults) set the Developer cap (3) and the budget rule that every scope and goal starts with. Ask the user only if they want different values; a squad-wide change is a `replace` operation in `process.local.md` (log it in `process-log.md`), a one-off goes in the scope or goal brief.

## 7. Keep or ignore the squad folder

Ask the user once how `<root>/.claude/squads/` is tracked. A long-lived squad keeps its `process.local.md`, `plugin.pin`, source map, `skills/` and each scope's brief and iterations there, and an ignored folder lives only on this machine. Options:

- **Commit the durable files only (recommended).** Write `<root>/.claude/squads/.gitignore` with these lines: `*/scopes/*/roles/`, `*/scopes/*/evidence/`, `*/scopes/*/roster.md`, `*/scopes/*/escalations.md`, `*/goals/*/roles/`, `*/goals/*/roster.md`, `*/goals/*/escalations.md`, `*.jsonl`, `*/_runtime/` (a runtime is rebuilt from the pin, never committed) and `_done/`. Notes, evidence, rosters and logs stay local; `process.local.md`, `plugin.pin`, `project.md`, `process-log.md`, `settings/`, `skills/`, and each scope's `scope.md`, `iterations/`, `tasks/` and each goal's `goal.md` and `shared/` are shared. Ticket evidence (`<ticket path minus .md>.evidence/`) is part of the repo, not the squad folder.
- **Commit everything.** Evidence and notes go into the history. Only the message logs are ignored: write `<root>/.claude/squads/.gitignore` with the lines `*.jsonl` (they hold message text) and `*/_runtime/` (rebuilt from the pin) and say so.
- **Ignore everything.** Add `.claude/squads/` to the project's `.gitignore`; use it for a short-lived squad.

Do what the user picks and tell them what you wrote. If `git check-ignore .claude/squads/<squad>/process.local.md` already matches a rule, say which one before adding anything.

Then tell the user to run `/squad:squad-start "<what you want done>"` for the first task or goal. Don't start anything yourself.
