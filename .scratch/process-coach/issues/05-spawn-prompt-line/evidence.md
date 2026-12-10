# Evidence 05: spawn prompt must not forbid data files
## Behaviour
- AC1, probe on 01's sha lineage (base 77742be, old line in this session's prompt: "read no other process file"): command `cat $SQUAD_DIR/base-failures.md`, result exit 0, file printed, no prompt, no denial. Result: not reproduced in this session. Cause of the earlier denial is unproven; the old line is the only text in the briefing that told the model not to read such a file, so the fix removes it.
- Change: one sentence in `bin/squad-spawn` (composed and legacy lines) and `bin/squad-lazy-hook`: "Your process rules are attached to this session (<path>); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name." Tests updated to the same text.
- AC2: `git grep 'read no other process file' -- bin tests` is empty (old hits remain only in `.scratch`).
- AC3: not probed live with the new line: the denial did not reproduce, and a new session needs a spawn by the Manager. The same `cat` runs clean in this session; a denial in a new-line session would be a new finding.
- AC4: `python3 -m unittest` run in `tests/`: test_squad_spawn 137 OK, test_squadruntime 74 OK, test_lazy_hook 3 OK, test_windows_safe 14 OK, test_utf8_helpers 14 OK, test_instructions 16 OK.

## Changelog lines
- The first prompt of a spawned or respawned role now says "read no other rule file" and tells it to read the data files its rules or task name (scope, goal, plan, tickets, base failures, changelog); before it said "read no other process file".
