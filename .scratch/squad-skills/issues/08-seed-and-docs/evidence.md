## Behaviour

Code sha eea2bdd (base a572ea0, ticket 01's passed head).

`squad-process scaffold` on an empty temp folder, then lint and the seam on it:

```
created skills/README.md
squad-process lint --squad-dir <squad>: exit 0
squad-process skills dev ... --dry-run: total	0	0, exit 0
```

A second scaffold keeps an edited README (`test_squadscaffold`, never-overwrites test).

The upgrade skill's wording was checked against ticket 07's `bin/squadupgrade.py` (branch `plugin-dev-skills-base-5`, read only, not merged here).

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadscaffold.py` | Ran 5, OK |
| `python3 tests/test_squad_start.py` | Ran 49, OK |
| `python3 tests/test_squad_spawn.py` | Ran 125, OK |
| `python3 tests/test_promotion_0_6_0.py` | Ran 3, OK |
| `python3 tests/test_old_language_inventory.py` | Ran 2, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |
| `python3 tests/test_dev_rules_size.py` | Ran 9, OK |
| `python3 tests/test_squadcompose.py` | Ran 44, OK |
| `bin/squad-process lint` | exit 0 |

No test added or newly skipped; two `test_squadscaffold` tests are extended.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadscaffold` layout and never-overwrites tests, 5 OK | scratch scaffold twice with an edited README: kept; `test_squadscaffold` ok | `squad-process scaffold` twice with an edit between: created, then kept |
| AC2 | `squad-process lint --squad-dir` on a scaffolded temp squad: exit 0 (01's head, no skill lint) | scaffold here, `lint --squad-dir` with 05's head: exit 0 (final in 06) | `squad-process lint --squad-dir` on it, also with 3423c91: exit 0 |
| AC3 | `squad-process-update/SKILL.md` steps 1-3: exit 3, `keep`, `take`; `squad-init/SKILL.md` §1 `skills/README.md`, §6 `skills/` | `git diff a572ea0 eea2bdd -- skills/` against contract §9: matches | read both documents: `keep`, `take`, exit 3, `skills/README.md` created, `skills/` committed |
| AC4 | `git diff a572ea0 eea2bdd`: changelog only adds `## v40 — unreleased` on top; `plugin.json`, `README.md` untouched | `git diff`: no changelog line removed; `plugin.json`, `README.md` unchanged | top section v40 with every item and why; older text, `plugin.json`, `README.md` unchanged |
| T1 | README seeded with `put`; no new mechanism, stdlib only | `git diff a572ea0 eea2bdd -- bin/` against `architecture.md`: conforms | not checked: technical, QA whitebox |
| T2 | grep hits `test_squad_start` 49, `test_squad_spawn` 125, `test_utf8_helpers` 14, `test_promotion_0_6_0` 3, plus `test_squadscaffold` 5, `test_dev_rules_size` 9, `test_squadcompose` 44: all OK | `python3 -m unittest` on 7 files (grep hits and touched): 226 OK | `tests/test_squadscaffold.py` 5 OK; other grep hits not run by me |
| T3 | `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16, all OK; no skip added | utf8, instructions, windows_safe in the 226 run ok; no `skip` added | not checked: technical, QA whitebox |

## QA blackbox

### QA blackbox: 08 Seed the squad skill folder and document it

Sha 788eec8 (code eea2bdd), base a572ea0. `squad-process scaffold` and `lint` on a `git archive` copy, SQUAD_* unset; the two skill documents and the changelog read at the sha. No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | scaffold, edit `skills/README.md`, scaffold again | file created; edit kept | pass |
| AC2 | live | `lint --squad-dir` on the scaffolded squad, with this sha and with 05's skill checks (3423c91) | exit 0 both | pass |
| AC3 | read | update skill and `squad-init` | `keep` and `take` per state, exit 3 for skill rows, same backup folder, upstream copies; `skills/README.md` created, `skills/` committed | pass |
| AC4 | read + compare | changelog top section; version files | `## v40 — unreleased` names folder, spawn delivery, `skills`, `skill:`, lint, upgrade, each with why; older text byte-identical; `plugin.json`, `README.md` unchanged | pass |

Also: `tests/test_squadscaffold.py` 5 OK. The seeded README matches what I saw on 01 to 07 (name rule, keys, roles, clash then `keep`, drop with `none`).

#### Verdict
PASS on 788eec8 (code eea2bdd).

#### Follow-ups (no written AC broken)
1. The changelog says `squad-respawn` refuses "before any worktree, label or herdr call". Live on 054f3b2 with a broken skill: exit 2, but after `herdr agent get` and a rename to `prev-<n>` and back. The agent and its folder are left as they were; only the wording is off.
2. The update skill's check step lists exit 0, 3 and 1, not exit 2, which `--check` returns for an unreadable flagged copy (07).

## QA whitebox

### QA whitebox: ticket 08, sha 788eec8 (code eea2bdd, base a572ea0) — PASS

Checked in a clone of my own, SQUAD_* unset.

#### Results
- AC1: scaffold creates `skills/README.md`; a second run keeps an edited one (probe and test).
- AC2: scaffolded with this branch, linted with 05's head (has 04's and 05's lint): exit 0. Formally 06 AC6.
- AC3: update skill names exit 3, `Skills:`, `keep`, `take`, per contract §9 and 07's behaviour; `squad-init` lists `skills/README.md` and `skills/`.
- AC4: only a new `## v40 — unreleased` block, no changelog line removed; `plugin.json`, `README.md` unchanged.
- T1: README seeded with `put`, no new mechanism.
- T2 + T3: 7 test files (grep hits, scaffold, utf8, instructions, windows_safe): 226 OK. No `skip` added.

#### Follow-ups (not blocking)
- The changelog's refusal line names stale, clash, orphan and unreadable copies; bad frontmatter refuses too.
