## Behaviour

Code sha 50d4b6c (base a572ea0, ticket 01's passed head); the later commit changes one test string and this file.

`squad-process lint --squad-dir` on a scratch squad with `skills/sq-gone` (a dangling link) and `skills/sq-long` (301 B description, a `squad-role` typo):

```
skills/sq-gone: not a skill folder (a file or a dangling link)
skills/sq-long: description and when_to_use are 301 bytes, over 300
skills/sq-long: no squad-roles
skills/sq-long: unknown key squad-role
skills/sq-long: no squad-why
skills/sq-long: squad-upstream must be proposed | local-only | rejected, got ''
exit 1
```

`squad-process skills dev` on the same squad, no `--dry-run`; `--out` was not created:

```
sq-gone: not a skill folder (a file or a dangling link)
sq-long: bad frontmatter: no squad-roles
exit 2
```

`bin/squad-process lint` on the repo as built: no output, exit 0. The same with `--squad-dir` on a copy of this squad's `process.local.md` and `settings/`: exit 0.

A missing `when_to_use` passes (it is optional); an empty or multi-line one fails (AC2 as the Tech Lead fixed it; `test_lint_writing_checks_read_prose_not_code` lints such a skill clean).

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadskills.py` | Ran 16, OK |
| `python3 tests/test_squadrules.py` (the other grep hit) | Ran 46, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |

No test is newly skipped; the dangling-link part of the AC6 test is left out, not skipped, where symlinks are not allowed.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadskills` test_lint_description_limit_counts_bytes: 300 B non-ASCII passes, 301 B fails with name and count, ok | lint probes: 300 B quoted exit 0; 301 B and 150+151 exit 1 with name and count | `squad-process lint --squad-dir`: 300 B ok, 301 B fails with skill and byte count; non-ASCII, quoted |
| AC2 | `test_squadskills` test_lint_description_must_be_one_non_empty_line, 7 cases, ok | lint probes: `>-`, indented line: exit 1; no `when_to_use`: exit 0; test 7 cases ok | same: missing, empty, block, continued fail for both keys; absent `when_to_use` passes |
| AC3 | `test_squadskills` test_lint_names_the_skill_for_each_check, L1, L2, L4-L7, L10 cases, ok | `test_squadskills` ok; bad-folder probes name the skill | same: L1, L2, L4-L7, L10 each exit 1 naming the skill |
| AC4 | `bin/squad-process lint` on the repo: no output, exit 0 | `squad-process lint` and `--squad-dir` live squad: exit 0 | `squad-process lint`, plain and with a copy of this squad dir: exit 0 |
| AC5 | `test_squadskills` test_lint_writing_checks_read_prose_not_code, ok | probes: ``` fence exit 0, prose hedge and 70-word line exit 1 | violation in prose fails, same text in a ``` fence passes (rule and skill alike) |
| AC6 | `test_squadskills` test_a_broken_squad_entry_is_refused_by_name; scratch squad: lint exit 1, skills exit 2, no `--out` | probes: dangling link, file, link to file exit 1 by name; `probe-ac11.py`: dangling folder exit 2 | bad entries named by `lint`; `sq-` ones: `skills dev` exit 2, no `--out`; README, dot-files pass |
| T1 | lint helper in `squadskills.py`, called from `cmd_lint`; flat frontmatter lines, stdlib only | `git diff a572ea0 8c67847` against contract §8 and `architecture.md`: conforms | not checked: technical, QA whitebox |
| T2 | `test_squadskills` 16 OK, `test_squadrules` 46 OK | `python3 -m unittest` on 9 files (grep hits and T3): 195 OK | `tests/test_squadskills.py` 16 OK, `tests/test_squadrules.py` 46 OK |
| T3 | `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16, all OK; no skip added | utf8, instructions, windows_safe in the 195 run ok; no `skipTest` added | not checked: technical, QA whitebox |

## QA whitebox

### QA whitebox: ticket 04, sha 8c67847 (code 50d4b6c + fc670c6, base a572ea0) — PASS

Checked in a clone of my own, SQUAD_* unset. Base contains 01's passed head 0fd5288.

#### Results
- AC1: 300 B passes with quotes stripped; 301 B and 150 + 151 fail with name and count. Non-ASCII case in the test.
- AC2: missing, empty, `>-`, indented line after a blank line: fail. No `when_to_use`: pass. Matches contract §8 L3.
- AC3: L1, L2, L4, L5, L6, L7, L10 each fail with the skill name (test, and 27 probes of mine).
- AC4: `squad-process lint` on the repo and with this squad's folder: exit 0.
- AC5: ``` fence passes, the same text in prose fails.
- AC6: dangling link, file, link to a file: named, lint exit 1; `README.md`, dot-files pass; `skills` exit 2, no `--out` for `sq-`.
- 01 AC11 still holds after the `skill_names` change (`probe-ac11.py`): exit 2, no `--out`.
- T1: lint helper in `squadskills.py`, called from `cmd_lint`; stdlib only. Contract §8 L1-L7, L10 match (GOAL-3b).
- T2 + T3: 9 test files (grep hits, utf8, instructions, windows_safe): 195 OK. No `skipTest` added.

#### Follow-ups (not blocking)
- `~~~` fences and 4-space code blocks are checked as prose (`bin/processlint.py` knows only ``` fences); rule bodies behave the same.
- `_writing` skips duplicates and the cross-body check covers rules only, so a skill that repeats a rule sentence passes. Worth a check when rules-to-skills moves text.
- For 06: `classify` now returns a broken `sq-` entry with `error` set; 07 is built without this change, so the join should show `upgrade --check` copes with one.
- A named pipe still hangs lint, as in 01 F1 (backlog).

## QA blackbox

### QA blackbox: 04 Lint checks the skill folders

Sha 8c67847 (code 50d4b6c), base a572ea0. `squad-process lint` and `skills` on a `git archive` copy, SQUAD_* unset, scratch squads and plugin roots with one fault per case. No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | 300 and 301 B, split over both keys, non-ASCII, quoted, squad and plugin skill | 300 passes; 301 fails with the skill and "301 bytes, over 300" | pass |
| AC2 | live | missing, empty (6 spellings), block (`\|`, `>` forms) and continued values, for both keys; absent `when_to_use`; indented `allowed-tools` list | bad ones fail naming skill and key; absent `when_to_use` and the list pass | pass |
| AC3 | live | L1, L2, L4, L5, L6, L7 (plugin `skills/`, `lean.json`), L10 (stale, clash, orphan), with good counterparts | each exit 1 naming the skill | pass |
| AC4 | live | `lint` on the copy, plain and with a copy of this squad's `process.local.md` and `settings/` | exit 0 | pass |
| AC5 | live | 17 texts in a rule and in a squad and plugin skill; the same in code blocks | rule and skill verdicts match; backtick fences pass; `~~~` fence, 4-space indented block and a 4-backtick fence around ``` still fail; ``` is the house code block | pass |
| AC6 | live | dangling link, file, link to file, loop, pipe as `sq-x` and non-`sq-` names; `README.md`, dot-files, valid linked folder | lint names each bad entry and passes the allowed ones; `sq-` entries: `skills` exits 2, dry and real, no `--out` | pass |

Also run: `tests/test_squadskills.py` 16 OK, `tests/test_squadrules.py` 46 OK.

#### Verdict
PASS on 8c67847 (code 50d4b6c), AC1 to AC6 (Manager `ANSWER 04: FINAL`: a code block in this repo is a ``` fence).

#### Follow-ups (no written AC broken)
1. A `~~~` fence, a 4-space indented block and a 4-backtick fence still get the writing checks, in rules and skills alike. Backlog. The Manager asked the Tech Lead to reword AC5.
2. `<squad>/skills/` without read permission: `lint` and `skills` end in a Python traceback (`PermissionError`).
3. `description:` given twice is accepted; the last value is measured.
