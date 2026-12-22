# 0049: The dashboard and its demo are removed

Status: accepted (Chieu, 2026-12-22: "remove the board as well, it is not really useful, I will rebuild if needed"). Supersedes ADR 0020; amends ADR 0026.

Seen in: no product scope. Chieu asked for this directly, as an exception to ADR 0047.

## Decision
- `squad-board`, `squad-board --demo`, its server, readers, page (`templates/board/`), fixture and tests are deleted. `squad-start` no longer prints a board command, and the `/squads` pane no longer offers one.
- The PO reads `/squads`, `squad-inbox` and `squad-report`.
- Code the `/squads` pane and the watchdog shared with the board stays, under names without "board": `squadfacts.py` (squads and row facts), `squadagents.py` (roster rows and herdr's list), `squadgit.py`, `squadtime.py`.

## Consequences
- Lost: the task stages, files, work-time swimlanes and permission-prompt panels of one goal or scope on one page.
- Parked questions stay in `open-questions.md`, written by `squad-inbox` and read by the Manager; no screen lists them.
- An old `board-ui.json` in a squad folder is left where it is; nothing reads it.
- A rebuild starts from git history: the last commit with the dashboard is `426bd2cf`.

## Alternatives rejected
- Remove only the demo: the dashboard was the larger cost, and Chieu does not use it.
