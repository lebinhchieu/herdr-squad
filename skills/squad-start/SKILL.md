---
name: squad-start
description: Start a task or a goal in the squad - makes its scope or goal folder and brief and starts a fresh Manager in a new herdr tab. Also restarts the Manager of an unfinished scope or goal. Use when the user asks to start, launch, kick off or resume work with the squad.
disable-model-invocation: true
---

# Start work with the squad

**Result: a new scope (a lone task) or goal (several scopes) with its own folder and brief, and a fresh Manager running in its own herdr tab.** The Manager sizes the work, proposes a plan to the PO, and spawns the pod. You only create the folder and start the Manager; `bin/squad-start` does both.

1. Check `HERDR_ENV` is `1`. If not, tell the user to open herdr and run this from a pane there.
2. Pick the squad: the name the user gives, else the only folder in `.claude/squads/`. Several and none named: run `squad-start --list` and show the user its numbered squads (read from folder names only), then use the name they pick. Check it has a `scopes/` folder. A squad with a `roster.md` at its top and no `scopes/` folder is the old flat layout: stop and tell the user to talk to its running Manager instead.
3. **Resuming?** If the user means unfinished work whose Manager is gone, run `squad-start --list --squad <squad>` and show the user its numbered open goals and lone scopes (a scope inside a goal is resumed through its goal; `_done/` is not listed), then do step 5a for it, run `squad-start --resume <name> [--model M] [--effort E] [--lazy]` and go to step 7. `--lazy` (only with `--resume`) starts the Manager and sends it no prompt, so it costs no tokens until the PO's first message (or a watchdog nudge), when it reads its notes; use it when the PO says to resume without waking the Manager yet. A scope inside a goal is resumed through its goal. In a terminal `squad-start --resume` with no name asks the same question itself (squad, then goal or scope); a session has no terminal, so always give the name.
4. **Take the request.** The text the user gave is the brief, as they wrote it. Plain text is a lone task. If it names several deliverables, or the user calls it a goal, suggest a goal and prefix it with `goal:`.
5. **Name it.** Run the command below with `--dry-run` first. It prints the folder it would create; the last part is the name (a ticket id like SEC-04 becomes `sec04`, otherwise a short slug). Show it to the user in one line and let them change it with `--name`. The Manager name `<squad>-mgr-<name>` must stay within 32 characters.
   **5a. Confirm the Manager's model and effort** (also before `--resume`). The `--dry-run` output (for a resume: `squad-start --resume <name> --dry-run`) ends with `manager model: … (from …)` and `manager effort: … (from …)`. Ask the PO once, with these options: **keep** (show the default, e.g. `sonnet / high`), **change model** (`opus`, `sonnet`, `haiku`), **change effort** (`low`, `medium`, `high`, `xhigh`, `max`). Pass a change as `--model` / `--effort` on the run below; the choice is recorded in the Manager's `.overrides` (ADR 0008), so a respawn keeps it. Keep means no flags. Never start the Manager before the PO answers.
6. Run:

   ```bash
   squad-start --squad <squad> "<text>" [--name <name>]
   ```

   If the plugin is loaded with `--plugin-dir` rather than installed, set `SQUAD_PLUGIN_DIR=${CLAUDE_PLUGIN_ROOT}` for the command so the Manager and everyone it spawns load it too.
   - **Any other error** is printed as is (a name already used, a name too long, a Manager that wouldn't start; nothing is left behind when the Manager fails). Fix it and run again.
7. Tell the user the scope or goal name and which herdr tab the Manager is in. From now on they talk to that Manager there. Each scope or goal has its own Manager, so several can run side by side in different tabs.
