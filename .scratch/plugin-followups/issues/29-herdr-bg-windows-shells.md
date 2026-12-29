# 29 herdr-bg sees background shells on Windows

Status: done (0.13.4)
Seen in: lastvil retune7, 2026-12-30: the watchdog started a PC sleep while a Developer waited on a background test run.

- Claude's task folder is `claude/`, without a uid, on Windows; the hook only looked in `claude-<uid>/` and dropped every shell.
- The hook matcher left out the PowerShell tool.
- Open: `test_e_no_jq_is_silent` needs the symlink right on Windows (not changed here).
