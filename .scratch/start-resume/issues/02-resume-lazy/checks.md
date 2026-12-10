| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `tests/test_squad_start.py::test_resume_lazy_sends_no_prompt_marks_the_manager_lazy_and_the_hook_briefs_it` OK (scope and goal: no `agent prompt` in the herdr log, JSON line, `.lazy` holds a session id); live run in `## Behaviour` | - | - |
| AC2 | `test_lazy_only_goes_with_resume_and_a_lazy_dry_run_shows_no_prompt` OK (rc 2 for text, `--in-goal`, bare `--lazy`) | - | - |
| AC3 | same test (`would run: ... --scope one --lazy`, no `--prompt`, herdr log empty) | - | - |
| AC4 | `tests/test_squadcommands.py::test_resume_lazy_follows_resume_for_every_open_goal_and_scope_and_waits_while_agents_work` OK (goal, scope, scope in a goal, wait, not on done) | - | - |
| AC5 | the first test above runs `bin/squad-lazy-hook` with the marker for a scope and a goal Manager: "read your notes <home>/roles/<mgr>.notes.md" and the marker goes; `tests/test_lazy_hook.py` 3 OK | - | - |
| AC6 | `grep -n -e '--lazy' bin/squad-start skills/squad-start/SKILL.md` hits the docstring and step 3 of the skill | - | - |
