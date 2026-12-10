## Behaviour

Code sha 48c2940 (base a572ea0).

`squad-spawn dev demo-1 --scope a --dry-run` on a scratch composed squad with `skills/sq-probe` and a project skill of the same name, runtime not materialised:

```
would deliver skills: sq-probe
warning: skill 'sq-probe' also exists in <tmp>/.claude/skills; that one wins the name, the delivered copy gets a prefixed name
exit 0
```

Nothing was written (the scope folder still holds only `scope.md`). With no skill to deliver the `would deliver skills:` line is left out.

Tests on 48c2940 (the other grep hits ran on 1ecc3b1; 48c2940 only renames a read variable and tightens the AC6 assert):

| Run | Result |
|---|---|
| `python3 tests/test_squad_spawn.py` | Ran 132, OK |
| `unittest discover -p test_windows_safe.py` | Ran 14, OK |
| `unittest discover -p test_utf8_helpers.py` | Ran 14, OK |
| `unittest discover -p test_instructions.py` | Ran 16, OK |
| `unittest discover -p test_squad_watchdog.py` (1ecc3b1) | Ran 121, OK |
| `grep -rl 'squad-spawn' tests/` test files plus `test_squadskills.py`, one file at a time | all OK |

No test is newly skipped.

### After QA whitebox return 1 (T3)

Code sha 31b9a87. The new test class had taken `PinnedBaseEngineTest`'s `skipUnless` guard; the guard is back on its class. `bin/` is unchanged since 48c2940.

| Run | Result |
|---|---|
| `python3 tests/test_squad_spawn.py` | Ran 132, OK |
| `SpawnSkillsTest PinnedBaseEngineTest` on a `--depth 1` clone (no base sha) | Ran 8, OK, 1 skipped (the old pinned-engine test, as on base) |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squad_spawn` test_lean_folder_holds_the_delivered_set_and_the_lean_skills, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | `squad-spawn qa-whitebox` (stub herdr): folder = plugin skill + `sq-probe` + lean; `--add-dir` |
| AC2 | `test_squad_spawn` test_user_config_gets_the_delivered_set_only_and_no_folder_when_it_is_empty, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | `SQUAD_SPAWN_USER_CONFIG=1`: delivered set only, `--add-dir`, no `--setting-sources` |
| AC3 | same test (second spawn), and test_user_config_env_restores_the_old_start, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | same, nothing delivered: no `--add-dir`, earlier folder removed |
| AC4 | `test_squad_spawn` test_a_pin_without_process_skills_delivers_nothing_and_warns_once, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | pin c8ea7a8: exit 0, nothing delivered, one warning |
| AC5 | `test_squad_spawn` test_lean_folder_holds_the_delivered_set_and_the_lean_skills (second spawn), ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | respawn same name after retargeting: skill removed |
| AC6 | `test_squad_spawn` test_each_name_clash_warns_once_and_the_spawn_goes_on, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | cwd, config and lean.json clashes: one warning each, spawn goes on |
| AC7 | `test_squad_spawn` test_dry_run_lists_the_names_and_writes_nothing_before_the_runtime_exists, ok; capture in Behaviour | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | `--dry-run`, runtime not built: names listed, no file changed |
| AC8 | - (QA blackbox live check) | - | `claude -p` on the start line: in-role lists and invokes `sq-probe` (token returned); out-role lists none |
| AC9 | - (QA blackbox live check) | - | unverified: needs a write to the user skills folder (Manager: no) |
| AC10 | `test_squad_spawn` test_a_refused_spawn_leaves_a_live_agents_folder_alone, ok | `SpawnSkillsTest` ok on full and `--depth 1` clones at 054f3b2 | live name refused: folder byte-identical, both paths |
| T1 | test_a_refused_skill_exits_2_before_any_label_or_herdr_call, ok; stdlib and bash only, copy in Python | `git diff a572ea0 5aa6dde -- bin/` against contract §6 and C1: conforms | not checked: technical, QA whitebox |
| T2 | `test_squad_spawn` 132 OK; grep hits OK; watchdog discover 121 OK | 5aa6dde: 20 files 644 OK, watchdog 121 OK; 054f3b2 changed tests: 176 OK | `tests/test_squad_spawn.py` 132 OK; other grep hits not run by me |
| T3 | `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16, OK | `--depth 1` clone: only the old test skips; utf8, instructions, windows_safe ok | not checked: technical, QA whitebox |

## QA whitebox

### QA whitebox: ticket 02, sha 054f3b2 (code 31b9a87) — PASS

#### Re-check (LC-3b)
- F1 fixed: the diff since 5aa6dde is the guard move in `tests/test_squad_spawn.py` plus evidence; `bin/` unchanged.
- `git clone --depth 1`: `PinnedBaseEngineTest` skipped, the 7 `SpawnSkillsTest` tests run, OK.
- Full clone: `test_squad_spawn`, windows_safe, utf8, instructions: 176 OK.
- Follow-up from the first round stands.

---
#### First round: sha 5aa6dde — FAIL (fixed)

#### F1 (breaks T3 and an existing test): `SpawnSkillsTest` took `PinnedBaseEngineTest`'s skip guard
- `tests/test_squad_spawn.py:1507-1509`: the new class was inserted between `@unittest.skipUnless(<base sha 2949573>)` and `class PinnedBaseEngineTest` (now line 1630). The decorator now guards `SpawnSkillsTest`.
- Shown on `git clone --depth 1` (no sha 2949573):
  - base a572ea0: `PinnedBaseEngineTest` skipped, OK.
  - 5aa6dde: `PinnedBaseEngineTest` ERROR; all 7 `SpawnSkillsTest` tests skipped, so AC1-AC7, AC10 and C1 have no cover there.
- Would pass: the decorator sits directly above `PinnedBaseEngineTest` again (put `SpawnSkillsTest` above it). On the shallow clone the old test skips and the 7 new ones run.

#### Checked, no finding (not re-checked on re-hand-in unless the code changes, LC-3b)
- `bin/squad-spawn` against the Change bullets and contract §6 duties 1-8: dry run before settings, worktree, label and herdr; folder rebuilt after the live-name check and before the lazy branch; warnings once; legacy and old pin. T1/C1 hold.
- 20 test files (grep hits, skills, utf8, instructions, windows_safe): 644 OK on a full clone; watchdog discover 121 OK.

#### Follow-ups (not blocking)
- `bin/squad-spawn` clash loop: where `<cwd>/.claude/skills` and `<config dir>/skills` are the same folder (project at `$HOME`), one clash warns twice.

## QA blackbox

### QA blackbox: 02 Deliver process skills with --add-dir at spawn

Sha 054f3b2 (code 31b9a87), base a572ea0. Live runs on 5aa6dde; `git diff --stat` to 054f3b2 shows no `bin/` file changed. Scratch squad and project, scratch clone of the plugin with one plugin skill committed and pinned, `squad-spawn` under `env -i` with a scratch HOME and a stub `herdr`/`claude`. Live runs replay the spawned start line in `claude -p` (haiku, Skill tool only). No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | lean spawn of `qa-whitebox` | folder holds the plugin skill from the pinned runtime, `sq-probe` and the two lean skills; start line has `--add-dir` | pass |
| AC2 | live | `SQUAD_SPAWN_USER_CONFIG=1` | exactly the delivered set; `--add-dir`, no `--setting-sources` | pass |
| AC3 | live | lean spawn, then user-config with nothing delivered | no `--add-dir`, folder removed | pass |
| AC4 | live | pin c8ea7a8: lean, user-config, dry run, no squad skills | exit 0, nothing delivered, one warning; none without squad skills | pass |
| AC5 | live | retarget `sq-probe`, spawn again, both paths | `sq-probe` gone | pass |
| AC6 | live | same name in `<cwd>/.claude/skills`, config `skills/`, `lean.json` | one warning each naming it, spawn goes on, lean copy skipped; config clash warns only on user-config | pass |
| AC7 | live | `--dry-run` before the runtime exists | `would deliver skills: sq-plug sq-probe`, no old-pin warning, no file changed | pass |
| AC8 | live (`claude -p`) | `qa-whitebox` and `dev` (in `squad-roles`), `qa-blackbox` (outside) | in: lists `sq-probe`, calls Skill `sq-probe`, returns the token that exists only in its body. Out: lists no `sq-` skill | pass |
| AC9 | not run | needs a write to the user skills folder; Manager `ANSWER 02: FINAL`: no | context only: the docs say the personal skill wins (not probed, `architecture.md` section 6); the Architect's probe N1 and mine show a project skill wins over the delivered one. The spawn warning for a config-folder clash prints (AC6) | unverified: needs a write to the user skills folder |
| AC10 | live | spawn the name of a live agent after changing the skill, both paths | refused, folder byte- and mtime-identical | pass |

Also: a project skill of the same name does win (invoked `sq-probe` returned the project text; the delivered one is listed with a path prefix), so the AC6 warning is true. A bad squad skill: exit 2 with no `herdr` call. `tests/test_squad_spawn.py` 132 OK.

#### Verdict
PASS on 054f3b2 (code 31b9a87): AC1 to AC8 and AC10. AC9 is unverified: needs a write to the user skills folder (Manager `ANSWER 02: FINAL`; the Manager offers Chieu the live run at the check-in). `tests/test_squad_spawn.py` 132 OK on 054f3b2.

#### Follow-ups (no written AC broken)
1. AC9 live run, if Chieu allows the temporary skill.
