# Evidence: 01 01 A manual resume starts the watchdog
sha: b8f2566

## Behaviour

Real run of `bin/squad-start` (temp squad, fake herdr that logs each call, HERDR_ENV=1, SQUAD_WATCHDOG unset), sha b8f2566:

```
--- dry-run  (squad-start --resume one --dry-run)
would run: .../bin/squad-spawn manager sq-mgr-one --scope one --prompt --prompt ...
would start the watchdog unless one is alive
manager model: opus (from template)   (nothing in the herdr log)
--- resume scope: rc=0, one JSON line on stdout
tab create --cwd <squad>/scopes/one --label watchdog --no-focus --workspace w5M
pane run p-new exec /usr/bin/python3 .../bin/squad-watchdog run --home <squad>/scopes/one --manager sq-mgr-one
--- resume goal
tab create --cwd <squad>/goals/big --label watchdog --no-focus --workspace w5M
pane run p-new exec /usr/bin/python3 .../bin/squad-watchdog run --home <squad>/goals/big --manager sq-mgr-big   (no --team-lead)
--- fresh watchdog.state.json beat:  watchdog lines in herdr log: 0
--- SQUAD_WATCHDOG=off:              watchdog lines in herdr log: 0
--- _resume_text (goal): squad-watchdog ensure --home /r/sq/goals/g1 && SQUAD=t SQUAD_DIR=/r/sq ... claude --resume ...
```

Tests (run from `tests/`, targeted per T1):

| File | Result |
|---|---|
| test_squad_start.py | 53 OK (4 new/changed: scope+goal start, fresh/off, herdr failure, dry-run) |
| test_squadcommands.py | 8 OK |
| test_squadtree.py (golden, fixtures regenerated) | 16 OK |
| test_squad_respawn.py / test_squad_watchdog.py (AC5) | 35 OK / 123 OK |
| SQ-10: test_windows_safe.py / test_utf8_helpers.py / test_instructions.py | 14 OK / 14 OK / 16 OK |

No test newly skipped. `grep -n start_watchdog bin/squad-respawn`: no hit.

## Review

Own check of each AC (sha b8f2566) plus a fresh sonnet reviewer on `git show HEAD` (77 tests re-run by it, all OK).

| AC | Result |
|---|---|
| AC1 | [ok] scope and goal: tab create + pane run with that home (test and live run) |
| AC2 | [ok] fresh beat: no tab line |
| AC3 | [ok] off: none; herdr failure: exit 0, one JSON line, `watchdog tab not opened` warning (detached fallback stopped in the test) |
| AC4 | [ok] new line printed, herdr log empty |
| AC5 | [ok] no `start_watchdog` in bin/squad-respawn; neither file touched; 35 + 123 tests OK |
| AC6 | [ok] text begins `squad-watchdog ensure --home <home> && `; test_squadcommands asserts it; fixtures: `git diff --stat HEAD~1 -- hooks` = tree.json 8, tree-herdr-down.json 8 (4 +/4 -, resume-session "text" lines only, as the Manager allowed) |
| AC7 | [ok] ADR 0039 names 0022 and 0037; "No watchdog starts here" gone |

Reviewer findings and what I did:
1. (medium) `&&` stops the pasted `claude --resume` when `squad-watchdog` is not on PATH or `ensure` exits non-zero. The AC fixes `&& `, and the sibling commands (`squad-inbox`, `squad-report`) are bare names too, so I kept it. Open for Chieu/Team Lead: `; ` or `|| true; ` would make it non-blocking.
2. (low) `bin/squad-watchdog:12` docstring and a comment at `bin/squad-spawn:706` still say start is "not at `squad-start`". AC5 says both are unchanged: left, follow-up.
3. (low) ADR 0026 line 24 does not mention the `ensure` prefix; 0039 documents it. Left (not in Files).
4. (low) No changelog entry; not an AC, left.
5. (nit) the `watchdog_alive` check in `resume()` repeats the one in `start_watchdog`; kept, it is the ticket's wording.
6. (info) a goal resume starts only the goal home's watchdog, as specified.
