# Evidence: 04 04 Bring the switch up to date with main

## Behaviour

Code sha `2ac7c82` = merge `b9f6eb3` (main `acd725d` into `124dcdc`, no conflicts) plus the fit. `cautoswitch` now resumes a `process-coach` pane (and still a `token-coach` one, for pins before 0.12.0) instead of asking it to run `squad-respawn`. Our ADR is `docs/adr/0042-account-switch-by-respawn.md`; main's 0041 is unchanged. No version bump: no plugin file differs from main. No full suite for the Developer (Tech Lead's).

How to check: `python3 -m unittest discover -s tests -p test_ca_autoswitch.py` (stubs only; a live switch is still unverified, as before).

Tests on `2ac7c82`, `PYTHONDONTWRITEBYTECODE=1`, one file at a time with `discover -s tests` (the later commit adds only `.scratch` files):

| File | Result |
|---|---|
| `test_ca_autoswitch.py` | 64 OK |
| `test_ca_launchers.py` | 86 OK, 3 skipped (this diff adds no skip) |
| `test_ca_install.py` | 22 OK |
| `test_ca_win.py` | 9 OK |
| `test_squad_spawn.py` | 139 OK |
| `test_windows_safe.py` (SQ-10) | 14 OK |
| `test_utf8_helpers.py` (SQ-10) | 14 OK |
| `test_instructions.py` (SQ-10) | 16 OK |

## Review

Fresh-context review (sonnet, high) of `b9f6eb3..2ac7c82` and the merge: no blocking findings. `git show --remerge-diff b9f6eb3` is empty (no merge conflict) and no further clash with main in the account-switch code. Table in `## Checks`.

| # | Finding | Outcome |
|---|---|---|
| 1 | Non-blocking: ticket file untracked and `evidence.md` not written yet | fixed: both committed with this section |

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| T1 | `git merge-base --is-ancestor <s> HEAD` for `0ce844b`, `124dcdc`, `acd725d`: rc 0 each | - | - |
| T2 | `test_unasked_agents_are_resumed_and_a_dry_run_asks_nobody`: `coach` (process-coach) and `coach-old` (token-coach) are cswitched, not asked; file 64 OK | - | - |
| T3 | duplicate ADR number prefixes in `docs/adr` (`uniq -d`): none, on HEAD and on main | - | - |
| T4 | `git grep -n 0041 -- docs CONTEXT.md tools` prints nothing | - | - |
| T5 | the 8 files in `## Behaviour`: all OK | - | - |
