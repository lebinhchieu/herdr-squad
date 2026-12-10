| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `tests/test_squad_start.py::test_resume_starts_the_watchdog_of_a_scope_and_of_a_goal_when_none_is_fresh` OK; live run in `## Behaviour` | - | - |
| AC2 | `test_resume_starts_no_watchdog_when_one_is_fresh_or_off` OK (fresh beat: no tab line) | - | - |
| AC3 | same test (`SQUAD_WATCHDOG=off`); `test_a_herdr_failure_while_starting_the_watchdog_only_warns` OK (exit 0, one JSON line, `watchdog tab not opened` on stderr) | - | - |
| AC4 | `test_resume_dry_run_says_it_would_start_the_watchdog_and_starts_nothing` OK | - | - |
| AC5 | `grep -n start_watchdog bin/squad-respawn` no hit; `test_squad_respawn` 35 OK, `test_squad_watchdog` 123 OK | - | - |
| AC6 | `tests/test_squadcommands.py` assertion on the first 5 words; `test_squadtree` golden regenerated (text lines only) 16 OK | - | - |
| AC7 | `ls docs/adr/0039-*.md`; `grep -c "0022" ... "0037"` in it; `grep -n "No watchdog starts here" bin/squad-start` no hit | - | - |
