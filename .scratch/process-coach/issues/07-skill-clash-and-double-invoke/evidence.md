# 07 Skill clash warning and double invoke

## Behaviour
Live probe could not run: a throwaway config dir has no login, and probe sessions stop at the folder-trust dialog. Real output, run twice per case (`claude -p --add-dir <add> -- "/sq-probe"`, `CLAUDE_CONFIG_DIR=<empty throwaway>`, cwd with `.claude/skills/sq-probe` printing MARKER-PROJECT; `<add>/.claude/skills/sq-probe` printing MARKER-DELIVERED):

| Case | Path | Marker loaded | Invocation count | Commands |
|---|---|---|---|---|
| project `.claude/skills`, same name | `<cwd>/.claude/skills/sq-probe` | unknown | unknown | run 1 and 2: `Not logged in · Please run /login` |
| user-config skill, same name | `<cfg>/skills/sq-probe` | unknown | unknown | same command with the copy in `<cfg>/skills`; not reached: no login; `~/.claude-2` never used |

Warning now (bin/squad-spawn): `skill 'X' also exists in <dir>; which copy loads under that name is unknown (not checked live)`. ADR 0038 N1 line says the same. Tests assert only the `also exists in <dir>;` prefix; test_squad_spawn 139, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16: OK.

F4 double invoke: cause not found. Ruled out in this repo: `bin/squadskills.py` and `bin/squad-process` (the seam writes each skill once into `roles/<agent>.skills/.claude/skills`, passed once through `--add-dir`); no text in the templates tells a role to invoke a skill. No session could be run to see the invocations, so the cause is not seen. Backlog: re-probe the clash and the count in a logged-in session (a person answers the trust dialog).

## Changelog lines
- `squad-spawn` skill name clash warning no longer says which copy wins: which loads under the bare name is unknown until checked live.
