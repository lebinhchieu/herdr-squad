# Evidence 01: merge origin/main

## Behaviour
Merge commit `fe50429` (parents `bcf662f`, `bee7bae`). The only conflict was `skills/squad-process-update/changelog.md`.

- `git merge-base --is-ancestor bee7bae HEAD`: exit 0. `git merge-base --is-ancestor bcf662f HEAD`: exit 0.
- Headings: `1:## v41 — unreleased`, `18:## v40 — 2026-12-06`; no `<<<<<<<`, `=======` or `>>>>>>>` line.
- v40 block against `bee7bae`'s: identical. v41 block against `bcf662f`'s old block: only the heading line differs.
- `git diff --name-only <merge-tree of bcf662f and bee7bae> fe50429`: `skills/squad-process-update/changelog.md` only.
- `.claude-plugin/plugin.json`: `"version": "0.11.9"`.
- 14 test files of AC5, each `python3 tests/test_<name>.py`, exit 0: squadtickets 6, old_language_inventory 2, promotion_0_6_0 3, squad_log_message 24, squad_respawn 35, squadruntime 74, squad_spawn 133, squad_start 49, squadtask 22, squadupgrade 41 tests; squad_watchdog 123 tests (run with `python3 -m unittest`, as the script run prints nothing).
- SQ-10 files: test_windows_safe 14, test_utf8_helpers 14, test_instructions 16 tests, all OK.
- `bin/squad-process lint`: exit 0, no output.
