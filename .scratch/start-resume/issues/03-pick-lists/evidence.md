# Evidence: 03 Numbered pick lists in squad-start
sha: 3df69a4

## Behaviour

Real runs of `bin/squad-start` on this repo's real squads (read-only: `--list` and a non-terminal `--resume`; REV-5a), sha 3df69a4:

```
$ squad-start --list                      (cwd = this worktree; walks up to the repo's .claude/squads) -> rc=0
  1  squad  accounts  30d ago
  2  squad  board     16d ago
  3  squad  plugin    18m ago
$ squad-start --list --squad plugin       -> rc=0
  1  goal   process-skills   just now  Big update: I would like to improve by leveraging Claude...
  2  goal   squads-ux        just now  1. Fix issue: when resuming, it should start manager's wa...
  3  scope  squads-mod       28d ago   I would like to build a new mod "/squads" command to show...
  4  scope  update-not-deny  35d ago   Update to not deny jira mcp usage and Remove "ask for tmp...
$ squad-start --resume --squad plugin </dev/null    -> rc=2, stdout 0 bytes; stderr = the list above, then
give a name (see the list above)
```

Scopes inside a goal (the other scopes of start-resume, squads-pane ...) are not rows. Pick runs through a pty in `tests/test_squad_start.py::PickListTest` (answer `2` starts the second squad's text work; `2`,`2` resumes the lone scope `lone` of squad b: the herdr log shows its `SCOPE_DIR`).

**Speed (AC5).** Scratch squad of 80 scopes (`scope.md` each): `find_squads` + `homes` + `render` in-process, 5 runs: 9.1 5.9 6.7 5.9 5.3 ms (the test measures 3.5 ms with `subprocess.run` and `Popen` patched to raise; limit 100 ms). Whole process `squad-start --list --squad s | wc -l` = 80 rows, 0.10 s wall (Python start and imports included).

Tests (run from `tests/`, targeted per T1):

| File | Result |
|---|---|
| test_squadpick.py (new, 4) | 4 OK |
| test_squad_start.py (5 new in `PickListTest`) | 60 OK |
| test_squadtree, test_squadcommands, test_templates, test_old_language_inventory, test_team_models, test_squadruntime, test_squad_respawn, test_squadboard_server, test_squad_watchdog (`grep -rl` hits for `squad-start` / `squadpick`) | all OK |
| SQ-10: test_windows_safe.py / test_utf8_helpers.py / test_instructions.py | 14 OK / 14 OK / 16 OK |

No test newly skipped (the pty class skips only where `os.openpty` is missing, i.e. Windows). No full suite (asked later through the Manager).

`git merge-base --is-ancestor 3c1e1d3 HEAD` (ticket 02's passed sha, stacked branch): exit 0.

## Review

Own check of each AC and of the diff (sha 3df69a4), plus a fresh sonnet reviewer on `git show HEAD`; the AC results are in `## Checks`. Reviewer: no AC miss and no bug; it re-ran test_squadpick and PickListTest (9 OK) and measured 80 scopes at 4.3 ms.

Incident: the reviewer probed with `squad-start "x"` while `SQUAD_DIR` was set in its environment, which started a real scope `x` and a Manager tab in the plugin squad. I stopped nothing else: its Manager process was already gone; I closed the tab (`herdr tab close w5M:tD`) and removed `scopes/x/` (made one minute earlier, only template files). Nothing else in the squad was touched.

Findings (all low) and what I did:
1. `--squad S` now looks only in the nearest `.claude/squads` above the current dir (before: the git root's). Ticket asks for the walk-up; left.
2. No squad found: exit 1 `no squad found ... (run /squad:squad-init)`, before exit 2 `pick a squad with --squad (found: )`. No test or caller depends on it; left.
3. With `SQUAD_DIR` set, `--list` without `--squad` prints the homes of that squad, not the squads (it is the squad). The skill's step 2 is for a session without `SQUAD_DIR`; left.
4. `--resume ""` (empty name) opens the pick; before it died `give the task as text`. No real caller; left.
5. A scope whose `goal:` names a goal already in `_done` is hidden from the list; `resume` refuses it too; left.

Follow-ups for the Team Lead (none breaks an AC): `README.md` and `templates/squad/process/starting.md` do not mention `--resume` with no name or `--list`; not in Files, left.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadpick::test_find_squads_takes_the_nearest_claude_squads_and_none_outside_a_repo` OK; `PickListTest::test_list_prints_...` runs `--list` outside any squad: rc 0, `no squad found` on stderr | - | - |
| AC2 | `PickListTest::test_two_squads_list_both_and_the_answer_picks_one_...` (list shows `1  squad  a`, `2  squad  b`; answer `2` creates the scope in squad b only) and `test_one_squad_or_squad_flag_shows_no_list` OK | - | - |
| AC3 | `PickListTest::test_resume_without_a_name_picks_the_squad_then_an_open_goal_or_lone_scope` OK (goal and lone scope with kind, name, age; the in-goal scope is no row; `2`,`2` resumes `lone`); `test_squadpick::test_homes_lists_open_goals_and_lone_scopes_only` OK | - | - |
| AC4 | `PickListTest::test_stdin_not_a_terminal_q_and_bad_answers_start_nothing` OK (non-tty rc 2, no prompt, `q` rc 1, three bad rc 2, no folder, empty herdr log); `test_squadpick::test_choose_...` OK | - | - |
| AC5 | `test_squadpick::test_the_list_needs_no_subprocess_and_renders_80_scopes_fast` OK (3.5 ms, patched subprocess); `grep -n -e subprocess -e squadboard bin/squadpick.py` no hit | - | - |
| AC6 | the text-start pick test asserts stdout is exactly one JSON line (manager and name checked); the pick list and prompt are on stderr | - | - |
| AC7 | `test_list_prints_...` asserts the skill holds `squad-start --list` and `squad-start --list --squad`; `test_instructions.py` 16 OK | - | - |
