# 0039: A manual resume starts the watchdog; an automatic respawn never does

Status: accepted (Chieu, 2026-12-10). Amends 0022 (the watchdog runs in its own herdr tab, one per home) and 0037 (the line "`squad-spawn` starts it again").

## Context
`squad-start --resume` started a Manager and no watchdog; the watchdog started only at the next non-Manager `squad-spawn` into the home. A resumed Manager that found the team idle waited with no watchdog to wake it. An automatic respawn (`squad-respawn`, the watchdog's cold-cache restart) is different: the watchdog that asked for it is already running.

## Decision
- **A manual resume starts the watchdog of its home unless one has a fresh heartbeat.** Two routes:
  - `squad-start --resume NAME` (plain or lazy) calls `start_watchdog` after the Manager spawn succeeded. It reuses the helper (heartbeat check, `SQUAD_WATCHDOG=off`, herdr tab, detached fallback). A goal home gets no Team Lead argument. A failure only warns; the JSON line is unchanged. `--dry-run` prints `would start the watchdog unless one is alive` and starts nothing.
  - The copied `Resume session` text (`claude --resume ...` of the Manager's own session) begins with `squad-watchdog ensure --home <home>; `. `ensure` is a no-op while the heartbeat is fresh. The `;` (ticket 04) lets the resume go on when `ensure` fails.
- **An automatic respawn never starts a watchdog.** `squad-respawn` and `squad-watchdog` are unchanged.
- A new scope or goal still starts none at `squad-start`; the first non-Manager `squad-spawn` (`ensure`) does, as 0037 says.

## Consequences
- A resumed Manager always has a watchdog, so an idle team is woken.
- The `resume-session` text in `squad-tree` JSON grows by the `ensure` prefix; the pane fixtures hold the new text.
- Reversible: `SQUAD_WATCHDOG=off`, or `squad-watchdog stop`.
