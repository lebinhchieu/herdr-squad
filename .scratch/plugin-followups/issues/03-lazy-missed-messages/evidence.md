# Evidence: 03 A lazily woken role misses messages sent while it was down

## Behaviour

CLI hook, so no screenshots. Tests: `tests/test_lazy_hook.py` (6, three new in `MissedMessagesTest`).

| AC | Evidence |
|---|---|
| AC1 | `test_listed_after_and_just_before_notes_not_others`: a record 5 s after the notes' mtime is listed as `<ts> tl: <text>`, text cut at 200 characters; a `to` of `dev-1 [ref]` matches |
| AC2 | same test: a record 60 s before the mtime is listed, before the later one (oldest first) |
| AC3 | same test: a record to `dev-2` and one 600 s before the mtime are not listed |
| AC4 | `test_no_file_bad_line_or_no_notes_still_prints_instruction`: no `messages.jsonl`, a non-JSON line and `[1]`, and no notes file: exit 0, the instruction printed, no "Messages to you" part |
| AC5 | `git grep -nF '0.12.0' -- .claude-plugin/plugin.json` prints nothing (exit 1); `plugin.json` is 0.12.1; changelog has `## v44 — 2026-12-11` above v43, in the file's format (added / changed / Deploy / Rollback) |
| AC6 | below |
| (Change) | `test_ten_newest_and_goal_home`: 8 scope + 8 goal records, the 10 newest are listed, interleaved by time, the newest last |

AC6: `git merge-base --is-ancestor 9f37e42e HEAD` exit 0; `git merge-base --is-ancestor 99e87411 HEAD` exit 0 (HEAD includes merge 365ae443 of 9f37e42e). `test_squad_usage` (42) and `test_squad_watchdog` (144) pass on the merge.

B1: the hook on a temp home with a `.lazy` marker, a notes file and a `messages.jsonl` (4 records: one 10 s after the notes to `dev-9`, one 60 s before to `dev-9 [r1]`, one to `dev-2`, one 600 s before). Exit 0. `additionalContext`:

```text
You were respawned and your session is new. Before answering, read your notes <home>/roles/dev-9.notes.md and continue from them. Your process rules are attached to this session (<home>/roles/dev-9.rules.md); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name. Messages to you since just before your notes were saved, oldest first:
2026-12-11T04:20:39.000Z tl: STATUS 3: pass line seen 60 s before notes
2026-12-11T04:21:49.000Z qa-1: HANDIN 3: sha abc, ran after the notes
Then answer this message.
```

SQ-10 (diff edits `bin/`): test_windows_safe (14), test_utf8_helpers (14), test_instructions (16) all OK. Also OK: test_lazy_hook (6), test_squad_usage (42), test_squad_watchdog (144), test_processlint (31), test_squadruntime (74), test_squadupgrade (41), test_squad_respawn (35), test_session_lookup (16), test_old_language_inventory (2), test_promotion_0_6_0 (3). No test added or changed a skip. Full suite not run (Tech Lead's). No Known failing on base.

## Review

Fresh sonnet/high subagent on 4c047000: AC1-AC5 hold, no blocker. Findings and what was done:

1. Output without messages was not byte-identical to before (a space became a newline): fixed, the same sentence order and spacing as before.
2. Whitespace in `text` is collapsed to one line before the 200-character cut: kept (one line each is the spec).
3. A naive `ts` was read as local time: fixed, read as UTC.
4. Invalid UTF-8 in one `messages.jsonl` dropped the other home's records: fixed, `errors="replace"`.
5. `text: null` prints `None`, a newline in `from` would break the one line: kept, no writer produces them.
6. Test: `+ 0.5` offsets had no effect (the ts has no fraction): fixed, whole-second offsets, so the interleave is real.
7. Changelog: the cautoswitch path and the respawn exception of the hold now named: fixed.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | test_lazy_hook: test_listed_after_and_just_before_notes_not_others, OK | - | - |
| AC2 | same test, OK | - | - |
| AC3 | same test, OK | - | - |
| AC4 | test_lazy_hook: test_no_file_bad_line_or_no_notes_still_prints_instruction, OK | - | - |
| AC5 | `git grep -nF '0.12.0' -- .claude-plugin/plugin.json` prints nothing; `grep -c '^## v44' changelog.md` 1 | - | - |
| AC6 | `git merge-base --is-ancestor 9f37e42e HEAD` and `99e87411 HEAD` exit 0; test_squad_usage, test_squad_watchdog OK | - | - |
