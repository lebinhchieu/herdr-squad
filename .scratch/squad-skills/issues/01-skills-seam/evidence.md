## Behaviour

Code sha e825a20 (base c8ea7a8).

`squad-process skills dev` on a scratch squad holding `skills/sq-probe`:

```
sq-probe	squad	13
total	1	13
exit 0
```

The same copy with `squad-base: 00000000` and no plugin skill of that name:

```
sq-probe: orphan, the squad copy has a squad-base but the plugin has no such skill; run `squad-process upgrade --check`
exit 2
```

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadskills.py` | Ran 10, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK (failed on base) |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |
| `python3 -m unittest discover -s tests -p test_squad_watchdog.py` | Ran 121, OK |
| `python3 -m unittest` in `tests/` (all of `tests/`, a superset of the T2 grep hits) | Ran 2167, 1 failure, 5 skipped |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_squadinbox` (in `tests/`) | Ran 59, OK |

The one failure was `test_squadinbox` `test_no_pyc`: it found the `bin/__pycache__` that the same run's imports had written. With that folder removed, the file passes. The diff adds no skip.

The 2167-test run came from an empty module list, so unittest discovered everything. It is not the suite owner's final-sha run: no `run_suite.py`, no receipt.

### After QA blackbox return 1 (AC11)

Code sha baac23f. A dangling symlink in a skill folder now exits 2 in the dry run and the real run, writes nothing, and names the skill and the file.

| Run | Result |
|---|---|
| `python3 -m unittest discover -s tests -p test_squadskills.py` | Ran 11, OK |
| the 24 test files that are touched or grep `squadskills`, `squadrules_cli` or `squad-process`, the three guard files among them | Ran 665, OK |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadskills` test_copies_the_delivered_set_and_prints_listing_bytes (known number 20), ok | `test_squadskills` 11 OK; delivered set, byte line and total read in the diff and run | `squad-process skills dev` on scratch squad and plugin root: `--out` = delivered set; byte lines match own count, cap 1536 (rerun on 0fd5288) |
| AC2 | `test_squadskills` test_targeting, ok | `test_squadskills` test_targeting ok; bad `squad-when` probes exit 2 | same command, list / `all` / `none` / `squad-when`, roles dev, qa-blackbox, manager: only own set |
| AC3 | `test_squadskills` test_a_squad_add_and_a_current_override_come_from_the_squad_folder, ok | `test_squadskills` add and override test ok | add and override (my recipe hash) come from the squad folder; override `none` drops it |
| AC4 | `test_squadskills` stale (also --dry-run and untargeted role), clash, orphan, bad frontmatter tests, ok | 13 `squad-when` probes and refusal tests: exit 2, no `--out` | stale, clash, orphan, bad frontmatter variants, `--dry-run`, other role: exit 2, no `--out`, message ok |
| AC5 | `test_squadskills` test_a_plugin_root_without_the_skills_folder_delivers_nothing, ok | `test_squadskills` old-root test ok (warning); probe: `total 0 0`, exit 0 | plugin root without `templates/squad/skills/`: `total 0 0`, exit 0, one warning only with a skill |
| AC6 | `test_squadskills` test_a_legacy_squad_gets_the_plugin_set_only, ok | `test_squadskills` legacy test ok (squad skill ignored); probe: exit 0 | no `process.local.md`: plugin set only, one warning only with a skill |
| AC7 | `test_squadskills` first test: --dry-run leaves --out absent, same stdout, ok | `--dry-run` probes: no `--out` created | `--dry-run` with new and existing `--out`: nothing written |
| AC8 | `test_windows_safe` 14 OK; `unittest discover -p test_squad_watchdog.py` 121 OK | `test_windows_safe` in the 952 run ok; watchdog discover 121 OK | `tests/test_windows_safe.py` 14 OK; `unittest discover -p test_squad_watchdog.py` 121 OK |
| AC9 | `test_squadskills` test_skill_hash, ok | `test_squadskills` test_skill_hash ok after the `_files` refactor | own recipe hash accepted; CRLF, `__pycache__` keep it; `squad-roles` edit makes it stale |
| AC10 | `cmp` of docs/adr/0038 with the scope draft: same; "Amended by 0038" in 0016 and 0023; 8 files in .scratch/squad-skills/issues/ | `cmp` ADR vs draft: same; `grep -c` 1 in 0016 and 0023; 8 tickets committed | `cmp` ADR same; 0016, 0023 amended; 8 tickets (05 draft edited later) |
| AC11 | `test_squadskills` test_an_unreadable_file_refuses_before_anything_is_written (dry and real run), ok | `probe-ac11.py`: dangling, unreadable file and folder, loop: exit 2, no `--out`; named pipe: hang 10 s (follow-up by Manager ruling) | `skills dev`, with and without `--dry-run`: dangling, chmod 000, loop, any role: exit 2, nothing written, skill and file named |
| T1 | symlinks followed (hash walk, copytree); stdlib only | `git diff c8ea7a8 baac23f` against `architecture.md`: conforms; stdlib only | not checked: technical, QA whitebox |
| T2 | one test per refusal and one for targeting; unittest over all of tests/ (superset of grep hits) 2167 run, only `test_no_pyc` (pyc artifact, 59 OK on a clean bin) | `python3 -m unittest` on 34 files (grep hits and touched): 952 OK | `tests/test_squadskills.py` 11 OK, watchdog 121 OK; grep hits not run by me |
| T3 | `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16, all OK; no skip added | utf8, instructions, windows_safe in the 952 run ok; one conditional symlink skip in the new test, runs here | not checked: technical, QA whitebox |

## QA blackbox

### QA blackbox: 01 Build and copy a role's process skills

Sha 2d5bac3 (code e825a20), base c8ea7a8. CLI runs on a `git archive` copy of the sha, SQUAD_* unset, scratch squads and a scratch `--plugin-root` with skills added (the branch's plugin set is empty). No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | `squad-process skills dev` with plugin and squad skills, extra files, a binary, symlinked skill and file, non-ASCII description, a 2000-char description | `--out` holds exactly the 6 delivered folders as plain files (but see finding 1); `<name> plugin/squad <bytes>` and `total 6 1638`; bytes match my own count of name + description + when_to_use, long one capped at 1536 | fail (finding 1) |
| AC2 | live | `squad-roles` list, `all`, `none`, other role; `squad-when` matching and not; roles dev, qa-blackbox, goal-home manager | each role got only its set; `none` and unmatched `squad-when` never delivered | pass |
| AC3 | live | squad add; override with the current hash; override with `squad-roles: none` | add and override come from the squad folder (squad body, no plugin extras); `none` override drops the skill | pass |
| AC4 | live | stale, clash, orphan; stale with `--dry-run` and with an untargeted role; bad frontmatter: no SKILL.md, no or unclosed `---`, no or empty or unknown role, bad `squad-when`, non-UTF8, a bad plugin skill; each beside a good skill | all exit 2, `--out` absent; refusals name the skill and `squad-process upgrade --check`, stale names both hashes; frontmatter ones name skill and reason | pass |
| AC5 | live | plugin root without `templates/squad/skills/`: squad skill, stale-looking skill, README only, no folder | `total 0 0`, exit 0; one warning only when the folder holds a skill | pass |
| AC6 | live | squad without `process.local.md`: plugin + squad skills, bad squad skill, README only | plugin set only, exit 0; one warning only when the folder holds a skill | pass |
| AC7 | live | `--dry-run` with no `--out` and with an existing one | same stdout as a real run; nothing created or changed | pass |
| AC8 | live (test run) | `tests/test_windows_safe.py` in the worktree; `unittest discover -p test_squad_watchdog.py` | 14 OK; 121 OK | pass |
| AC9 | live | computed the section 3 recipe myself (with `squadrules.normalize`), used it as `squad-base`; then CRLF copy, `__pycache__`, edits | my hash is accepted and equals the one the stale message prints; CRLF and `__pycache__` keep it; editing `squad-roles`, body, extra file, binary or a file name changes it | pass |
| AC10 | live | `cmp` ADR 0038 with the scope draft; grep 0016, 0023; list `.scratch/squad-skills/issues/` | ADR same; both amended; 8 tickets. 05 differs from the draft only by lines added after the commit | pass |

Also run: `tests/test_squadskills.py` (see check table).

#### Verdict
FAIL on 2d5bac3: AC1, finding 1 (Manager `ANSWER 01: FINAL`). AC2 to AC10 pass. Return 1.

#### Findings
1. A dangling symlink in a squad skill folder that targets the role: `--dry-run` exits 0 and prints `sq-x squad 15`, `total 1 15`; the real run exits 1 with a Python traceback (`shutil.Error`), prints nothing on stdout and leaves a partial `--out/sq-x/`. AC1 says the seam copies exactly the delivered set and prints the lines; contract section 6 says a refusal exits 2 before writing, and 6.1 makes the dry run spawn's refusal point (ticket 02). Breaks AC1 and contract section 6. Expected, in the seam: an unreadable skill file is a refusal like bad frontmatter, exit 2 naming the skill and path, in the dry run and the real run, nothing written, one test.

#### Follow-ups (no written AC broken)
2. The committed copy of ticket 05 lags the scope draft (its AC5 and one bullet); it should ride a later branch.
3. A home without `scope.md`: `skills dev` delivers and exits 0; `compose dev` on the same home exits 2 (team undecided).

#### Re-check on 0fd5288 (code baac23f), return 1 fixed
`git archive` copy of the sha; my earlier probes run on 2d5bac3 and 0fd5288 and diffed: the only differences are the broken-link cases.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | the AC1 probe again | same 6 folders and lines | pass |
| AC11 | live | each with and without `--dry-run`: dangling link top, nested, as SKILL.md, in a plugin skill, in an untargeted, `squad-when`-unmatched and `none` skill; chmod 000 file, SKILL.md, subfolder; self and parent link loops; a valid linked folder | every unreadable one: exit 2, no traceback, no `--out`, skill and file named; the valid link is delivered | pass |
| AC2 to AC7, AC9 | live | earlier probes again | unchanged | pass |
| AC8 | live (test run) | `test_windows_safe`, watchdog tests in the worktree; also `test_squadskills.py` | 14 OK, 121 OK, 11 OK | pass |

AC10 not re-run: no document of it is among the changed files except the 01 ticket's new AC11 line.

#### Verdict on 0fd5288 (code baac23f)
PASS, AC1 to AC11 (Manager `ANSWER 01: FINAL`: the two findings below are follow-ups). AC10 re-checked: the committed 01 ticket matches the draft; ADR files unchanged.

#### Follow-ups (no written AC broken)
1. A named pipe inside a skill folder hangs `skills dev`, with and without `--dry-run` (stopped after 20 s). Hand-made input only. Backlog.
2. A squad override that is a dangling link is ignored: exit 0, no warning, the plugin skill is delivered. The Manager asked the Tech Lead for an AC on ticket 04 (non-folder or dangling entry in `<squad>/skills/` is a lint error naming it); QA blackbox checks it live there.
3. The committed copy of ticket 05 lags the scope draft.
4. A home without `scope.md`: `skills` delivers, `compose` refuses.

## QA whitebox

### QA whitebox: ticket 01, sha 0fd5288 (code baac23f, base c8ea7a8) — PASS

Verdict: PASS. Manager ruling (FINAL, ANSWER 01): the named pipe (F1) is outside AC11 and is a follow-up, already in `tasks/backlog.md`.

#### F1: a named pipe in a skill folder hangs the seam (follow-up by ruling)
- `bin/squadskills.py:76` (`_files`) opens every entry; `open()` on a pipe with no writer blocks for ever. Both `--dry-run` and the write hang (killed at 10 s).
- New in baac23f: on 2d5bac3 the dry-run exited 0 and the write exited 1 (`copytree` refused the pipe).
- `_files` runs for every skill of the effective set, targeted or not, so one pipe in `<squad>/skills/` would hang every spawn once ticket 02 calls the dry-run.
- AC11 says "an entry that cannot be read (a dangling symlink) exits 2". A pipe blocks and does not error, so whether AC11 covers it is the ruling.
- Would pass: `_files` stats each entry (following links) and refuses anything but a regular file or folder before opening it, with the same "cannot read <file>" line. No extra test needed.

#### Checked
- AC11: dangling symlink, unreadable file, unreadable subfolder, symlink loop, unreadable skill folder, dangling entry in a plugin skill under a squad override, and in a skill the role is not targeted by: exit 2, no `--out`, names skill and path, dry and real run. Script: `probe-ac11.py`.
- The `_files` refactor keeps the hash order; `test_skill_hash` passes.
- 34 test files (grep hits, touched, utf8, instructions, windows_safe): 952 OK. `test_squadskills` 11 OK, watchdog discover 121 OK.
- AC1-AC10, T1, T3 as on 2d5bac3: ADR identical to the draft, tickets committed.

#### Follow-ups (not blocking)
- A skill folder that is itself a dangling symlink is skipped silently (`bin/squadskills.py:35`, `skill_names`): a missing squad override delivers the plugin skill instead. The Manager puts it in 04 AC6.
- `classify` keeps a `kind` for a skill with `error` set (an unreadable plugin file under an override reads as stale): ticket 07 should check `error` first.
- `tests/test_squadskills.py`: the AC11 test is commented `# AC1`; where symlinks cannot be created it skips, so AC11 has no cover there.
- Committed ticket 05 is behind the scope draft.
