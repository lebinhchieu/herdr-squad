# Evidence: 02 02 Account switch moves squad agents by notes and respawn

## Behaviour

Code sha `c9e52e7`. A squad agent with a roster row that is off its workspace default is asked to write notes and `squad-respawn`; everyone else is `cswitch`ed as before. `CSWITCH_RESPAWN=off` restores resume.

How to run: `cautoswitch --once --dry-run` (logs `would ask`, prompts nothing). Tests: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests/test_ca_autoswitch.py tests/test_ca_launchers.py tests/test_ca_install.py tests/test_ca_win.py`.

Targeted tests (stub herdr/claude), final run: `Ran 181 tests ... OK (skipped=3)` (those four files), and `test_ca_autoswitch.py` alone on `c9e52e7`: `Ran 64 tests ... OK`. The 3 skips are older tests; none of the new ones skips. The other `grep -rl` hits (`tests/run_suite.py`, `tests/fixtures/board/t28/*.md`) are the runner and fixture text, not test files. SQ-10 (`test_windows_safe`, `test_utf8_helpers`, `test_instructions`): Ran 44 tests in 5.775s OK.

Live run, read-only (REV-5a, 2026-12-11): the new `squad_panes` / `SQUAD_ROLE` / roster / `herdr agent get` parsing on this machine's 14 squad panes: every pane gave an account, a role, `notes` eligibility and a status (`idle`, `done`, `working`); `tokens.bg` was empty on all, so its non-empty shape was not seen live (same field `cswitch` reads).

**Unverified until a real switch:** that the asked agent follows the ask and respawns itself; the new pane's account (needs the `~/.bashrc` `cdefault` line). Not run live, so that no real session is moved.

## Review

Fresh-context review (sonnet, high) of `ad4282e..0697d91`; table in `## Checks`. Fixes in `c9e52e7`.

| # | Finding | Outcome |
|---|---|---|
| 1 | failed respawn left the old pane never moved | fixed: pinned only while another pane has the name; tested |
| 2 | wake marker expired while an ask held the workspace | fixed: age counts from the end of the hold |
| 3 | first-ask time dropped while a resume was in flight | fixed: kept while a cswitch result is awaited |
| 4 | unknown herdr state / failed prompt backs off with no resume (until 100%) | not changed: design section 4 says back off; follow-up |
| 5 | docs blurred "not `working`" and panes without `SQUAD_NAME` | fixed |

Deviations from the design, for the Tech Lead:
- The ask is one line (a typed newline could submit early); same content.
- The first-ask time is kept until the whole batch is back (or 30 min), not dropped after one wake step, so a deferred resume still counts from the ask (T6).
- "Moved" = the name is on a pane it did not have at the ask, or a second pane on the asked account; a wrong-account respawn then meets the loop guard.

Follow-ups: finding 4; two asks on agents that stay `working` hold both `MAX_INFLIGHT` slots (design risk, also delays a full account's resume); a `--lazy` respawn that lands off default has no turn, so the loop guard's `claude --resume` may find no conversation (not verified; the same holds for any lazy pane `cswitch` resumes).

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| T1 | `test_unasked_agents_are_resumed_and_a_dry_run_asks_nobody` + older tests unchanged: OK; Windows is the `os.name == "nt"` guard, no test of its own | - | - |
| T2 | `test_asked_agent_respawns_and_the_batch_is_woken_after_it`: OK | - | - |
| T3 | `test_busy_pane_is_not_asked_and_at_most_two_move_at_once`, `test_a_full_account_is_resumed_at_once_when_not_working`: OK | - | - |
| T4 | `test_asked_agent_...`, `test_ask_timeout_resumes_...`, `test_respawn_that_lands_off_default_...`: OK | - | - |
| T5 | `test_busy_pane_...at_most_two_move_at_once` (`deferred: ask dev-e`): OK | - | - |
| T6 | `test_asked_agent_...` (nobody woken while open; sender woken after): OK | - | - |
| T7 | `git diff -U0 ad4282e -- .../cautoswitch` added lines matching ` -> account `, ` done`, ` skipped:`: 0; dry run: OK | - | - |
| T8 | `mod.pause(300)` is 60 with an ask open, 300 after: OK | - | - |
| T9 | `HANDOFF.md`, `README.md`, `skill/SKILL.md` in the diff; `test_ca_install` / `test_ca_launchers`: OK | - | - |
| T10 | four `test_ca_*` files: 181 tests OK (skipped=3) | - | - |
