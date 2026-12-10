# Evidence: 03 A rule header can name its skill
sha: 3e8f685
## Behaviour
Code sha 3e8f685 (base c8ea7a8).

- A rule file or an overlay `replace`/`add` takes `skill: sq-<name>`. In a rule file it goes after `phase:`.
- `squad-process lint` rejects a value that is not one `sq-` name, an empty value included: `skill 'sq-a, sq-b' is not one sq-<name>`.
- The effective rule carries `skill`. An overlay `replace` keeps the plugin rule's value unless it gives its own.
- Composed text does not print the header. No rule file got a `skill:` line.
- Not checked here: that the named skill exists or reaches the rule's roles (contract section 8, L9).

Checks:
- `squad-process lint --hashes`: base and branch byte-identical (341 lines, sha256 716b1170ef2a95b0).
- Test files that grep for `squadrules` or `squadcompose`: `Ran 247 tests ... OK`.
- `tests/test_utf8_helpers.py`: `Ran 14 tests ... OK`.
- `tests/test_instructions.py`: `Ran 16 tests ... OK`.
- `tests/test_windows_safe.py`: `Ran 14 tests ... FAILED (failures=1)`, the one finding being `bin/squad-watchdog:953: write_text()`, the row in `base-failures.md`.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `squad-process lint --hashes` on git archive c8ea7a8 and on 3e8f685 (SQUAD_* unset, same --squad-dir): both exit 0, 341 lines, sha256 716b1170ef2a95b0 | `lint --hashes` in own clones of c8ea7a8 and 3e8f685, `cmp`: identical, 341 lines; also with `--squad-dir` | `squad-process lint --hashes` on both shas, plain and `--squad-dir`, `cmp`: identical, 341 lines |
| AC2 | `test_squadrules`: test_a_skill_line_changes_the_hash, ok | `skill: sq-x` added to a rule in a throwaway clone, hashes compared: only that rule changed | `lint --hashes` after adding `skill: sq-x` to CORE-1, CLOSE-2 in a copy: only that hash moved |
| AC3 | `test_squadrules`: test_skill_is_one_sq_name_on_a_rule_and_an_overlay_op, ok | `squad-process lint` probes: `sq-x` exit 0; no prefix, two, empty, twice exit 1 | `squad-process lint` on rule, overlay replace and add: good exit 0; bad, two, empty, twice exit 1 |
| AC4 | `test_squadcompose` compose goldens, unchanged, ok | `squad-process compose` base vs branch, 10 roles, live overlay: 0 diff lines | `squad-process compose`, 10 roles, 3 homes, base vs branch: 60 identical |
| AC5 | `test_squadrules`: test_effective_rules_carry_skill_through_replace_and_add, ok | `test_squadrules` new replace/add test: ok on branch, errors on base code | out: not observable (`lint --hashes --squad-dir` identical with and without `skill:`) |
| T1 | C8: `skill` is only in the hash through its own attribute line (AC1 proves no hash moved) | `git diff c8ea7a8 3e8f685` against contract §7 and C8: conforms | not checked: technical, QA whitebox |
| T2 | test files that grep for squadrules or squadcompose: 247 tests OK | `python3 -m unittest` on the 13 grep hits plus utf8 and instructions: 277 OK | `python3 tests/test_squadrules.py` 49 OK, `tests/test_squadcompose.py` 44 OK |
| T3 | `test_utf8_helpers` 14 OK, `test_instructions` 16 OK, `test_windows_safe` 14 run, 1 failure: the base-failures row `bin/squad-watchdog:953` | `test_windows_safe`: only `bin/squad-watchdog:953`; no `skip` added in the diff | not checked: technical, QA whitebox |

## QA whitebox

### QA whitebox: ticket 03, sha 3e8f685 (base c8ea7a8) — PASS

Checked in a clone of my own at 3e8f685, SQUAD_* unset.

#### Results
- Diff: `bin/squadrules.py`, `bin/squadcompose.py`, `tests/test_squadrules.py`, as the ticket lists. No rule file got a `skill:` line.
- Contract §7 (GOAL-3b): one header line, one `sq-` name, in `PLUGIN_ATTRS` and `OVERLAY_ATTRS`, changes the hash. Matches. `architecture.md` C8 holds.
- T2 + T3: the 13 grep-hit test files plus `test_utf8_helpers` and `test_instructions`: 277 OK. `test_windows_safe`: 14 run, 1 failure, only `bin/squad-watchdog:953` (base row).
- AC1: `lint --hashes` base and branch identical (341 lines, 716b1170ef2a95b0), also with the plugin squad's overlay.
- AC3: live probe: `sq-x` (also trailing space, CRLF) lints; no prefix, two names, empty, given twice fail.
- AC4: composed rules for all 10 roles, live overlay and scope home: no difference base to branch outside the stamp line.
- The two new lint/compose tests fail against base code, so they test the change.
- Callers (REV-2b): `Rule`/`Eff` take `skill` as a default argument; upgrade and upstream loop over `PLUGIN_ATTRS` and their tests pass. No migration.

#### Follow-ups (not blocking)
- `bin/squadupgrade.py:376`: the `file:` docstring lists `roles/aware/when/topic`; it now takes `skill:` too (`phase:` was already missing).
- `CONTEXT.md:108`: the Rule entry does not name `skill:` (promotion task).
- 05 / 01: the `sq-` name pattern will exist in `squadrules._SKILL` and in `squadskills.py`; one constant would do.

## QA blackbox

### QA blackbox: 03 A rule header can name its skill

Sha 3e8f685, base c8ea7a8. All runs on `git archive` snapshots in scratch, SQUAD_* unset. CLI only, no screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | `squad-process lint --hashes` on both shas, plain and with this squad's overlay (20 ops), `cmp` | byte-identical, 341 lines | pass |
| AC2 | live | added `skill: sq-x` to CORE-1 and to CLOSE-2 in a throwaway copy, compared hashes | only the edited rule's hash changed | pass |
| AC3 | live | lint on a plugin rule, an overlay `replace` and an overlay `add`: good names; `sq-a, sq-b`, `sq-a sq-b`, empty, `foo`, `x-sq-a`, `sq-`, `sq-A`, `sq-a_b`, `sq-a--b`, quoted, two `skill:` lines | good ones exit 0; every bad one exit 1 naming the file, line and value (or "given twice") | pass |
| AC4 | live | `compose` for 10 roles on a scope, a design scope and a goal home, plain and with the overlay, base vs branch; also with `skill:` on CORE-1 and on overlay ops | 60 compositions identical; the header is never printed | pass |
| AC5 | out: not observable | `lint` and `lint --hashes` on a `replace` plus `add` with and without `skill:`; `squad-process rule`; `compose` | lint exit 0 both ways; `rule` and `compose` print no `skill`; `--hashes` lists plugin rules only, identical both ways. No user command shows `skill` on an effective rule. The Developer's `test_effective_rules_carry_skill_through_replace_and_add` is ok, which is context, not my observation | out (Manager ruling) |

Also run: `tests/test_squadrules.py` 49 OK, `tests/test_squadcompose.py` 44 OK.

#### Verdict
PASS on 3e8f685 for AC1 to AC4. AC5 is out: not observable by a user; QA whitebox owns it through the Developer's test (Manager `ANSWER 03: FINAL`).

#### Follow-ups (no written AC broken)
1. Live check of lint L9 (contract section 8) on the ticket that ships it; QA blackbox runs it.
2. Contract section 7 says "next to `roles:`", but `skill:` is accepted only after `phase:` (order `roles, aware, when, topic, phase, skill`); on a rule with `topic:`, right after `roles:` fails with "attribute lines out of order". Wording fix for the Tech Lead.
