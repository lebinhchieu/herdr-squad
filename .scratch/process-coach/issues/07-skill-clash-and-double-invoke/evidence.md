# 07 Skill clash warning and double invoke
sha: 49b8f23
## Behaviour
Live probe could not run: a throwaway config dir has no login, and probe sessions stop at the folder-trust dialog. Real output, run twice per case (`claude -p --add-dir <add> -- "/sq-probe"`, `CLAUDE_CONFIG_DIR=<empty throwaway>`, cwd with `.claude/skills/sq-probe` printing MARKER-PROJECT; `<add>/.claude/skills/sq-probe` printing MARKER-DELIVERED):

| Case | Path | Marker loaded | Invocation count | Commands |
|---|---|---|---|---|
| project `.claude/skills`, same name | `<cwd>/.claude/skills/sq-probe` | unknown | unknown | run 1 and 2: `Not logged in · Please run /login` |
| user-config skill, same name | `<cfg>/skills/sq-probe` | unknown | unknown | same command with the copy in `<cfg>/skills`; not reached: no login; `~/.claude-2` never used |

Warning now (bin/squad-spawn): `skill 'X' also exists in <dir>; which copy loads under that name is unknown (not checked live)`. ADR 0038 N1 line says the same. Tests assert only the `also exists in <dir>;` prefix; test_squad_spawn 139, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16: OK.

F4 double invoke: cause not found. Ruled out in this repo: `bin/squadskills.py` and `bin/squad-process` (the seam writes each skill once into `roles/<agent>.skills/.claude/skills`, passed once through `--add-dir`); no text in the templates tells a role to invoke a skill. The Developer could run no session. QA blackbox later ran two live probes in a trusted folder (lean and `SQUAD_SPAWN_USER_CONFIG=1`, delivered copy only, haiku/low): one `Skill(sq-probe)` call each. The double invoke did not reproduce; its cause is still not found, and this does not prove it is gone. Backlog: check which copy loads in a clash, in a logged-in session (the table above stays unknown: those probes had no same-named second copy).

## Changelog lines
- `squad-spawn` skill name clash warning no longer says which copy wins: which loads under the bare name is unknown until checked live.

## QA whitebox

### QA whitebox: ticket 07 (skill clash warning is unverified; probe skill ran twice)

Sha `49b8f23` (code `9392c17`, base `d416db2`). Detached worktree. **Verdict: PASS**.

#### Checks
| AC | Result |
|---|---|
| AC1 | The ticket and BA F3 allow "unknown" when the throwaway config has no login. I re-ran the Developer's command twice in a scratch cwd (`.claude/skills/sq-probe` plus `--add-dir` copy): both runs print `Not logged in · Please run /login`. The table in the evidence has both cases, two runs each, with commands. No `~/.claude-2` used |
| AC2 | `bin/squad-spawn` 377-384: the warning reads `also exists in <dir>; which copy loads under that name is unknown (not checked live)`; no "wins" left in `bin`, `tests`, `docs`, `templates`, `agents`, `skills`. ADR 0038 N1 line says the same. `test_squad_spawn` (`also exists in <dir>;` prefix) OK |
| AC3 | "Cause not found", with what was ruled out (`bin/squadskills.py`, `bin/squad-process`: one `--add-dir`, one copy per skill; no template tells a role to invoke a skill). I grepped both: no invoke instruction. Backlog line: re-probe in a logged-in session |
| AC4 | No probe agent was spawned (the Developer's runs were `claude -p`); nothing to retire |
| AC5 | test_squad_spawn 139, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16 OK; also test_squadskills 19. `## Changelog lines` present |

#### Follow-ups (not blocking)
1. `shared/contracts/skills.md` line 85 still says "Claude Code ranks those above an add-dir skill and gives the add-dir one a prefixed name" (the Tech Lead's update of 6.5 and 11 is pending).
2. The project-folder case does not need a throwaway config: a logged-in default config can run it. Whether to spend a real login on it (E4 says throwaway only) is Chieu's call; today both cases stay "unknown".

## QA blackbox

### QA blackbox, ticket 07, sha 49b8f23: PASS (F3 and F4)

Setup: scratch squad `s` (pin d416db2 base, run with the branch's `bin/`), delivered skill `<squad>/skills/sq-probe` for qa-blackbox, stub `herdr`; a same-named skill committed in `<repo>/.claude/skills/sq-probe` (the spawn's cwd copy), and a throwaway config dir `$TMPDIR/tmp.SD2TmmcMcw/skills/sq-probe` with `SQUAD_SPAWN_USER_CONFIG=1`. `~/.claude-2` never used. No UI, no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| F3 project copy | live | `squad-spawn qa-blackbox k1 ...` with `.claude/skills/sq-probe` in the cwd | stderr: `warning: skill 'sq-probe' also exists in <cwd>/.claude/skills; which copy loads under that name is unknown (not checked live)`; no "wins" | pass |
| F3 user-config copy | live | same with `SQUAD_SPAWN_USER_CONFIG=1`, config dir holding the skill | two warnings, the second `also exists in <cfg>/skills; which copy loads ... is unknown (not checked live)` | pass |
| F3 no clash | live | spawn after removing the project copy | no "also exists" line | pass |
| F3 docs | live | read `docs/adr/0038` N1 line (branch) | says which copy loads is unknown, ticket 07 recorded no live probe could run; `squad-spawn` "claims nothing" | pass |
| Ticket AC1 / AC3 text | shot | Developer's evidence.md | table has both cases "unknown" with the `Not logged in` runs; F4 cause "not found", with what was ruled out | pass (as the ticket allows) |
| F4 one invocation | live | after Chieu trusted `.worktrees/qab-scratch/proj` (05's probe): scratch squad `f4` pinned to 49b8f23, `<squad>/skills/sq-probe` (description: "Use when asked to report the probe status"), two real spawns with `--prompt 'Report the probe status of this squad.'` (haiku/low): `probe-f4a` lean, `probe-f4b` with `SQUAD_SPAWN_USER_CONFIG=1` | each pane shows one `Skill(sq-probe)` then `PROBE STATUS: MARKER-DELIVERED`; each session transcript has exactly 1 Skill call (a82689fe-..., 2956785d-...) | pass |

#### Notes
- The pilot's double invoke did not show in these two runs (one skill, delivered copy only, haiku). This does not prove the cause is gone.
- Both probes retired.
