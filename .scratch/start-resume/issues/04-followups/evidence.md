# Evidence: 04 Follow-ups of 01 to 03
sha: 016507f

## Behaviour

Text-only ticket; checks are the ACs run on sha 016507f (code sha 57c3720, then ADR 0039 line and evidence) (stacked on 03: `git merge-base --is-ancestor f438db2 HEAD` exit 0).

- AC1: `tests/test_squadcommands.py` now asserts `words[:4] == ["squad-watchdog", "ensure", "--home", "/r/sq/goals/g1;"]` (a `;` joined to the home, no `&&`); OK (9 tests). Fixtures regenerated with `python3 tests/test_squadtree.py --regen`; `git diff --stat f438db2 -- hooks`:
  ```
   hooks/squads/fixtures/tree-herdr-down.json | 8 ++++----
   hooks/squads/fixtures/tree.json            | 8 ++++----
   2 files changed, 8 insertions(+), 8 deletions(-)
  ```
  4 `resume-session` text lines per fixture, only `&& ` -> `; ` after the ensure. `tests/test_squadtree.py` OK.
- AC2: `grep -n 0039 bin/squad-watchdog bin/squad-spawn` -> `bin/squad-spawn:707` and `bin/squad-watchdog:13`. `git diff -U0 f438db2 -- bin/squad-spawn bin/squad-watchdog` shows only comment lines (spawn 706-707, watchdog docstring 12-13); no code line.
- AC3: `grep -n ensure docs/adr/0026-squads-pane-lists-every-home.md` -> line 24 names `squad-watchdog ensure --home <home>; ` and ADR 0039. `grep -n -e '--list' -e '--lazy' README.md templates/squad/process/starting.md` -> README.md (2 lines) and starting.md (1 line).
- AC4 (each run as `python3 tests/<file>`, from the worktree):

| File | Result |
|---|---|
| test_instructions, test_templates, test_windows_safe, test_utf8_helpers | OK |
| `grep -rl 'starting.md\|squad-start' tests/` hits: test_squadtree, test_squadcommands, test_rules_wording, test_squad_watchdog, test_squadruntime, test_team_models, test_squadboard_server, test_squad_respawn, test_squad_start | OK (test_squadcommands after the one-line fix) |
| test_old_language_inventory (also a hit) | FAILED on base (ticket 03's `bin/squadpick.py:114`, `size:` not in the allow-list); fixed by the Team Lead's DECISION 04, see below: now OK |

- Outside Files, by the Team Lead's DECISION 04: `bin/squadpick.py` lines 113-115, loop variable `size` renamed `step` (no behaviour change; ticket 03's regression of `test_old_language_inventory`, which matches `size:`). Re-run: test_old_language_inventory OK, test_squadpick OK, test_squad_start OK.
- One line beyond `Files:` (reviewer finding): `docs/adr/0039-manual-resume-starts-watchdog.md:11` wrote the prefix with `&& `; now `; `, so it agrees with ADR 0026, the code and the fixtures. Text only; revert if the Manager rules it out.

## Review

Own read of the diff plus a fresh sonnet reviewer (read-only; ran `bash -n bin/squad-spawn` and `ast.parse` of `bin/squad-watchdog`, both OK).

Findings: (1) the resume text is valid bash, the `RT=$(...) &&` chain after the `;` is unchanged; (2) `bin/squad-spawn` and `bin/squad-watchdog` differ in comment/docstring lines only, and the wording matches ADR 0039 and `squad-start --help`; (3) README, starting.md and ADR 0026 agree with `squad-start --help`; (4) fixtures: 4 text lines each, `&& ` to `; ` only. One defect: ADR 0039 line 11 still said `&& ` (not in Files) - fixed, see Behaviour. Outside Files: `bin/squadpick.py` 113-115 `size` -> `step` (3 lines, same loop, DECISION 04) so the old-language inventory passes; no allow-list entry.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadcommands` OK (asserts `;`); `test_squadtree` OK; `git diff --stat f438db2 -- hooks` = 2 files, 8+/8- | - | - |
| AC2 | `grep -n 0039 bin/squad-watchdog bin/squad-spawn` hits both; `git diff -U0` comment lines only | - | - |
| AC3 | ADR 0026 line 24 names ensure and 0039; README (2) and starting.md (1) hit `--list`/`--lazy` | - | - |
| AC4 | the files above OK; test_old_language_inventory OK after the `step` rename in squadpick.py | - | - |
| AC5 | `squad-evidence check` exit 0 (see HANDIN) | - | - |
