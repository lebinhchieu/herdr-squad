# Evidence 03: copy the Coach settings file at upgrade
sha: 3546fea
## Behaviour
- `bin/squadupgrade.py`: `coach_settings()` gives `copy` (old file only), `same`, `differ` or none (no old file, or the target plugin has no `templates/squad/settings/process-coach.json`). `--check` prints a `settings:` line and writes nothing; `--apply --yes` copies the bytes (`shutil.copyfile`, old file stays) and adds a `process-log.md` row, also when the pin is current (the `nothing to do` exit now needs no pending copy); without `--yes` it exits 3 `NOT APPLIED`, nothing written. Both files, differing bytes: exit 0 and a notice naming both, `process-coach.local.json wins`; neither is written. No overlay or skill line is touched.
- `skills/squad-process-update/SKILL.md`: step 2 names the copy and the both-files edit rule.
- Tests: `tests/test_squadupgrade.py::CoachSettings` (3 tests: AC1+AC3+AC5 byte check, AC2, AC4 incl. no target template).
- Run (`cd tests && python3 -m unittest <file>`), all OK: `test_squadupgrade` 53, `test_squadskills`, `test_squadscaffold`, `test_old_language_inventory` (the `grep -rl` hits), `test_windows_safe`, `test_utf8_helpers`, `test_instructions` (SQ-10).

## Changelog lines
- `squad-process upgrade` copies `settings/token-coach.local.json` to `settings/process-coach.local.json` (`--check` lists it, `--apply --yes` copies and logs, also when the pin is current); the old file stays for old pins.
- Through 0.12.x an edit to the Coach settings goes into both files (new pins read the new one, old pins the old one); both present: `process-coach.local.json` wins and nothing is written. Overlay and skill lines keep `token-coach`.

## Checks



<!-- ticket 03 checks: Dev column filled; QA columns are theirs -->
| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `CoachSettings.test_copy_check_apply_and_second_apply`: OK | `CoachSettings.test_copy_check_apply_and_second_apply` read and run (53 OK in test_squadupgrade); `--check` exit 0 names the copy, no yes exit 3, snapshots equal; copy is `shutil.copyfile`, CRLF bytes kept; second apply prints `nothing to do`, snapshot equal; `process-log.md` row read in code (`bin/squadupgrade.py` 690-694, 704) | check, apply, second apply on a 0.11.8-pin squad: copy byte-identical, old kept, log rows, second apply nothing to do: pass |
| AC2 | `CoachSettings.test_both_files_differ_is_a_notice_and_writes_nothing`: OK | `test_both_files_differ_...` run OK; by hand same-bytes: check and apply exit 0, apply prints `nothing to do`, nothing written; differ: both modes exit 0, text names both files and `process-coach.local.json wins` | both files differ: check and apply exit 0, name both, `process-coach.local.json wins`, nothing written: pass |
| AC3 | same test as AC1 (no-yes apply: exit 3, snapshot equal): OK | same test as AC1: `--apply` without `--yes` exit 3, `NOT APPLIED`, snapshot of the squad equal | `--apply` without `--yes`: exit 3 NOT APPLIED, nothing written: pass |
| AC4 | `CoachSettings.test_no_old_file_or_no_target_template_is_unchanged`: OK | `test_no_old_file_or_no_target_template_is_unchanged` run OK; no `settings:` line, no `settings/` dir created; the code returns None without the old file or without `templates/squad/settings/process-coach.json` | no old file: no settings line, no file created: pass |
| AC5 | AC1 test compares overlay and `skills/` bytes before and after: OK | AC1 test compares `process.local.md` and `skills/` bytes before and after `--apply --yes`: equal; the diff adds no write to either path | overlay op and skill naming `token-coach` byte-identical after apply: pass |
| AC6 | files listed in Behaviour: OK; `## Changelog lines` present | `python3 -m unittest` run on test_squadupgrade (53), test_squadskills (19), test_squadscaffold (5), test_old_language_inventory (2), test_windows_safe (14), test_utf8_helpers (14), test_instructions (16): all OK, none skipped; `grep -rl` hits are the first four; `## Changelog lines` read | not mine (tests, changelog lines): QA whitebox |

## QA whitebox review

### QA whitebox: ticket 03 (copy the Coach settings file at upgrade)

Sha `3546fea` (base `77742be`, 02's passed sha). Detached worktree. **Verdict: PASS**.

#### Checks
See `checks.md` (my column). Targeted runs, all OK, none skipped: test_squadupgrade 53, test_squadskills 19, test_squadscaffold 5, test_old_language_inventory 2, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16.
Diff read: `bin/squadupgrade.py` (`coach_settings`, `coach_lines`, `cmd_check`, `cmd_apply`), `skills/squad-process-update/SKILL.md` (one line, matches the code), the 3 new tests. Only the `Files:` entries plus the test file changed.

#### Probe by hand (fixture of the new tests, pin current)
| Case | `--check` | `--apply --yes` |
|---|---|---|
| same bytes | exit 0, no settings line | exit 0, `nothing to do` |
| new name is a dangling symlink | exit 0, says copy | exit 0, copy writes through the link |
| new name is a directory | exit 1, `IsADirectoryError` traceback | exit 1, same traceback, nothing written |

#### Follow-ups (not blocking, SQ-29: no AC names these input kinds)
1. `bin/squadupgrade.py` `coach_settings`: `new.exists()` is False for a dangling symlink, so `copyfile` writes through it to the link target. Use `os.path.lexists`.
2. Same function: `new` is a directory, `new.read_bytes()` raises and `--check` and `--apply` exit 1 with a traceback. Treat a non-file as a notice.
3. In `cmd_apply` the `settings:` copy row rides `skill_rows`; a failed later write leaves the copied file but no log row (the pin is written last, so a re-run sees `same` and logs nothing). Low risk.

## QA blackbox review

### QA blackbox, ticket 03, sha 3546fea: PASS

Setup: own detached checkout of 3546fea; scratch squad `a` scaffolded with pin 0.11.8 c8ea7a8 (old pin from a `git archive`, passed as `--old-root`), holding `settings/token-coach.local.json` (marker entry), an overlay op `roles: token-coach` and a squad skill `squad-roles: token-coach`. No UI, so no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | `upgrade --check`; `--apply --yes`; second `--apply --yes`; `--check` | check: line "copy settings/token-coach.local.json to settings/process-coach.local.json (the old file stays; ...)", tree checksum unchanged. apply: exit 0, `process-coach.local.json` byte-identical to the old file (`cmp`), old file unchanged, 2 rows in `process-log.md` (upgrade, copy). second apply: "already on plugin 0.11.9 ...; nothing to do", nothing changed; check has no settings line | pass |
| AC2 | live | both files present with different bytes: `--check`, `--apply --yes`; same bytes | differing: both exit 0, line names both files and says `process-coach.local.json wins`, nothing written (checksum equal). same bytes: no settings line, nothing written | pass |
| AC3 | live | `--apply` without `--yes` | exit 3, `NOT APPLIED (add --yes ...)`, tree checksum unchanged | pass |
| AC4 | live | squad with no `token-coach.local.json`: `--check`, `--apply --yes` | no settings line; no coach settings file created | pass |
| AC5 | live | overlay and skill naming `token-coach`, before and after `--apply --yes` | `process.local.md` and `skills/sq-probe/SKILL.md` byte-identical (`cmp`); lint exit 0 | pass |
| AC6 | not mine | tests, `## Changelog lines` present in evidence.md | QA whitebox | n/a |
| extra | live | pin already current, only the old file: `--check`, `--apply --yes` | copy listed and made, row logged | pass |

#### Follow-ups (no AC broken)
- `upgrade` on a pin that is not materialised stops with "the pinned runtime is missing ... build it with `squad-process runtime`" (exit 1); needs `--old-root` for my scratch squad. Same on base; not part of this ticket.
