## Behaviour

Code sha aee9b87 (base: 04's head 2222495 merged with 03's passed head 657a943).

`squad-process lint --squad-dir` on a scratch squad: `sq-probe` (`squad-when: design = yes`, cites `[REV-99]`), `sq-lone` (no pointer), an overlay `add` SQ-1 with `skill: sq-probe` and SQ-2 with `skill: sq-gone`:

```
skills/sq-probe/SKILL.md:9: [REV-99] cites a rule that does not exist
SQ-2: skill: sq-gone: the body does not name `sq-gone`
SQ-2: skill: sq-gone: no such skill
warning: SQ-1: skill: sq-probe: squad-when `design = yes` is narrower than the rule's when: `always`
warning: sq-lone: no rule points at this skill
exit 1
```

`bin/squad-process lint` on the repo as built: no output, exit 0, both with `SQUAD_DIR` unset and with this squad's.

AC5 `replace` cases, on a `git archive` copy of the repo where CLOSE-1 has `skill: sq-probe` (`squad-roles: all`), the squad adds `sq-other` (`squad-roles: token-coach`), and the overlay replaces CLOSE-1:

```
--- (a) no skill:, body without the name
CLOSE-1: skill: sq-probe: the body does not name `sq-probe`
warning: sq-other: no rule points at this skill
exit 1
--- (b) no skill:, body with the name
warning: sq-other: no rule points at this skill
exit 0
--- (c) skill: sq-other
CLOSE-1: skill: sq-other: the skill does not reach manager (squad-roles: token-coach)
warning: sq-probe: no rule points at this skill
exit 1
```

How it behaves:
- An `[ID]` error in a squad skill file starts with `skills/<name>/...`, relative to `<squad>`; a plugin skill file starts with `templates/squad/skills/...`.
- An L9 error names the rule ID and the skill (effective rules carry no file or line).
- An overlay `replace` with no `skill:` keeps the plugin's skill and takes the overlay's body, so a body without the backticked name fails.
- A legacy squad (no `process.local.md`) gets L9 against the plugin skill set only, as delivery does.
- When the overlay cannot be applied (a stale hash), lint prints `warning: rule skill: lines not checked: <reason>`.
- Warnings are as the Tech Lead fixed them (`ANSWER 05`): none for a `squad-roles: none` skill.

Also on this branch: the AC5 line of the 04 ticket copied from the scope folder (Team Lead `DECISION 05`), and the Warnings bullet of the 05 ticket.

Tests (run in `tests/` with `python3 -m unittest`):

| Run | Result |
|---|---|
| the 12 `grep -rl 'squadrules\|squadskills\|squad-process lint' tests/` hits | Ran 231, OK |
| `test_windows_safe`, `test_utf8_helpers`, `test_instructions` | Ran 44, OK |

No test is newly skipped.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadskills` test_lint_unknown_pointer_in_a_skill_file: plugin and squad skill file, file:line, ok | `test_squadskills` ok; probe symlinked skill with `[REV-999]`: exit 1, file:line | `squad-process lint --squad-dir`: unknown ID in squad, plugin, extra files: exit 1, file:line |
| AC2 | `test_squadskills` test_lint_skill_line_of_a_rule: no such skill, role, aware, no backticks, overlay `add`, ok | probes: aware, all, none: exit 1 with the missed roles; `test_squadskills` ok | overlay `add` and plugin rule: no skill, role, aware, no backticks: exit 1 each |
| AC3 | `test_squadskills` test_lint_warnings_print_and_exit_zero: both warnings, exit 0, ok | probes: narrower `squad-when` exit 0 with warning; test ok | narrower `squad-when`, unpointed skill: warning, exit 0; `none` skill: no warning |
| AC4 | `bin/squad-process lint` on the repo: no output, exit 0 | `squad-process lint`, also with this squad's folder: exit 0 | `squad-process lint`, plain and with a copy of this squad dir: exit 0 |
| AC5 | scratch runs in `## Behaviour`: overlay `add`, `replace` with and without `skill:` | - | `add`, `replace` with and without `skill:`: L9 applies, exit 1 on each fault, 0 when good |
| T1 | `lint_pointers` in `squadskills.py`, called from `cmd_lint`; one name pattern `squadrules._SKILL`; stdlib only | `git diff 8c67847 3423c91 -- bin/` against contract §7, §8: conforms | not checked: technical, QA whitebox |
| T2 | 12 grep-hit test files: Ran 231, OK | `python3 -m unittest` on 15 files (grep hits and T3): 275 OK | `python3 -m unittest test_squadskills test_squadrules` 68 OK; other grep hits not run by me |
| T3 | `test_windows_safe`, `test_utf8_helpers`, `test_instructions`: Ran 44, OK; no skip added | utf8, instructions, windows_safe in the 275 run ok; no `skip` added | not checked: technical, QA whitebox |

## QA whitebox

### QA whitebox: ticket 05, sha 3423c91 (code aee9b87) — PASS

Checked in a clone of my own, SQUAD_* unset. Base holds the passed heads of 03 (3e8f685) and 04 (8c67847).

#### Results
- AC1: unknown `[ID]` in plugin and squad skill files fails with file and line, also through a symlinked skill folder.
- AC2: no such skill, role not reached (`roles:` and `aware:`), body without the backticked name, overlay `add`: each errors. `squad-roles: none` and `all` behave.
- AC3: narrower `squad-when` and unpointed skill warn, exit 0.
- AC4: lint on the repo and with this squad's folder: exit 0.
- T1: `lint_pointers` in `squadskills.py`; one name pattern `squadrules._SKILL`; contract §7, §8 L8, L9 match (GOAL-3b). `_pointer_files` has one caller.
- T2 + T3: 15 test files: 275 OK. No `skip` added.

#### Follow-ups (not blocking)
- With a stale overlay hash, lint prints "rule skill: lines not checked" and exits 0, so the plugin rules' `skill:` lines go unchecked in that squad too (spawn refuses it anyway).

## QA blackbox

### QA blackbox: 05 Lint checks rule and skill pointers

Sha 3423c91 (code aee9b87). `squad-process lint` on a `git archive` copy, SQUAD_* unset, scratch squads and plugin roots. No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | unknown ID in a squad and plugin `SKILL.md`, extra file, frontmatter, symlinked skill; known and squad-added IDs | unknown: exit 1 with file, line and ID; known pass | pass |
| AC2 | live | `skill:` from overlay `add` and a plugin rule: no such skill, `roles:` or `aware:` not reached, no backticked name | each exit 1 naming rule, skill and reason | pass |
| AC3 | live | narrower `squad-when` (extra key, fewer values, other value), equal and wider; unpointed skill, `squad-roles: none` | warnings print, exit 0; none for equal, wider or `none` | pass |
| AC4 | live | `lint` on the copy, plain and with a copy of this squad's overlay and settings | exit 0 | pass |
| AC5 | live | overlay `add`; `replace` with its own `skill:`; `replace` without one over a plugin rule with `skill:` (good, no name, role dropped by override, skill gone) | L9 applies in all three; this also shows the effective rule keeps `skill` (03 AC5) | pass |

Also run: `python3 -m unittest test_squadskills test_squadrules` 68 OK.

#### Verdict
PASS on 3423c91 (code aee9b87).

#### Follow-ups (no written AC broken)
None.
