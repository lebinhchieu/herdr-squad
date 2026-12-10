# Evidence 03: copy the Coach settings file at upgrade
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
| AC1 | `CoachSettings.test_copy_check_apply_and_second_apply`: OK | (QA whitebox fills) | (QA blackbox fills) |
| AC2 | `CoachSettings.test_both_files_differ_is_a_notice_and_writes_nothing`: OK | (QA whitebox fills) | (QA blackbox fills) |
| AC3 | same test as AC1 (no-yes apply: exit 3, snapshot equal): OK | (QA whitebox fills) | (QA blackbox fills) |
| AC4 | `CoachSettings.test_no_old_file_or_no_target_template_is_unchanged`: OK | (QA whitebox fills) | (QA blackbox fills) |
| AC5 | AC1 test compares overlay and `skills/` bytes before and after: OK | (QA whitebox fills) | (QA blackbox fills) |
| AC6 | files listed in Behaviour: OK; `## Changelog lines` present | (QA whitebox fills) | (QA blackbox fills) |
