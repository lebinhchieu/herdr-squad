# 24 Two agents starting at once can lose a roster entry

Status: ready-for-agent
Blocked by: 19
Aim: Keep every roster entry when agents start together
Estimate: 1h
Depends on: 19

Source: scope team-switch, Tech Lead, 2026-12-11, found by reading the code (not seen live). Accepted by Chieu 2026-12-11.

## Problem
`squad-usage --set-session` reads `roster.md`, edits it and writes it back with no lock, and truncates it first. Two agents respawning at once can lose one session id, or one reads an empty roster. Ticket 21 respawns a whole team at once.

## Change
- In `set_session` (`bin/squad-usage`): take a lock before the read, drop it after the write. The lock is the directory `<roster>.lock` made with `mkdir` (works on every platform). A waiter's 5 s restart when the lock's `st_mtime_ns` changes. After 5 s on one unchanged lock it re-stats, removes it and takes the lock itself. Only when the lock cannot be removed or made (not a directory, not empty, no permission) does it go on without it.
- Write a temp file beside the roster, then `os.replace` it onto `roster.md`, keeping the file mode. On Windows `os.replace` raises `PermissionError` while a reader holds the file: retry for up to 5 s, then fail; no temp file stays either way.

## AC
- AC1: while `roster.md.lock` exists, `--set-session` leaves `roster.md` unchanged; once it is removed, the id is written.
- AC2: with a `roster.md.lock` nobody removes, `--set-session` still writes the id and exits 0 within 10 s.
- AC3: after the call there is no `roster.md.lock` and no temp file beside the roster.
- AC4: with an `os.replace` that raises `PermissionError` once, the id is written.
- AC5: with a left-behind `roster.md.lock` and 12 parallel `--set-session` calls, all 12 rows are kept.

Not covered: a `roster.md` that is itself a symlink, hand edits of `roster.md` by agents, and the retire rewrite in `bin/squad-close`.

Extend `tests/test_squad_usage.py`; no new file.
Files: `bin/squad-usage`, `tests/test_squad_usage.py`.
SQ-10: also run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` and quote the result.

## Comments
