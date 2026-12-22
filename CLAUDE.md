# CLAUDE.md

## Agent skills

### Issue tracker

Issues and specs live as local markdown in `.scratch/` (committed with the repo).

- One feature per directory: `.scratch/<feature-slug>/`.
- The spec is `.scratch/<feature-slug>/spec.md`.
- Tickets go one per file at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`. Never put several tickets in one file.
- Triage state is a `Status:` line near the top of each file, using a label from the table below.
- Comments and history go at the bottom of the file, under `## Comments`.
- **"Publish to the issue tracker"** means: create the file under `.scratch/<feature-slug>/`.
- **"Fetch the relevant ticket"** means: read the file at the path or number the user gives.
- **Wayfinding (`/wayfinder`):**
  - The map is `.scratch/<effort>/map.md`.
  - Each child ticket is `issues/NN-<slug>.md`, with a `Type:` line (research / prototype / grilling / task) and a `Status:` line (claimed / resolved).
  - Blocking is a `Blocked by: NN, NN` line. A ticket is unblocked once everything it lists is resolved.
  - The frontier is the open, unblocked, unclaimed tickets; the lowest number goes first.
  - To claim, set `Status: claimed` before any work.
  - To resolve, add `## Answer`, set `Status: resolved`, and add a pointer to the map's Decisions-so-far.

### Triage labels

The default vocabulary, written as the `Status:` value:

| Label | Meaning |
|---|---|
| `needs-triage` | Maintainer needs to evaluate this issue |
| `needs-info` | Waiting on the reporter for more information |
| `ready-for-agent` | Fully specified, ready for an AFK agent |
| `ready-for-human` | Requires human implementation |
| `wontfix` | Will not be actioned |

### Domain docs

Single-context: one `CONTEXT.md` and `docs/adr/` at the repo root.

- Before exploring, read `CONTEXT.md` and any ADRs in `docs/adr/` that touch the area you're working in. If they don't exist, carry on and don't mention it. `/domain-modeling` creates them when terms or decisions get settled.
- Use the glossary's terms in issue titles, test names and proposals. A concept missing from the glossary is either invented language or a real gap; note the gap for `/domain-modeling`.
- If your output contradicts an ADR, say so explicitly instead of overriding it.

## Running tests

- The default is targeted tests: the test files touched plus the hits of `grep -rl` over `tests/`. The size's suite owner (S the Developer, M QA whitebox, L the Tech Lead) runs the full suite once, on the final sha, after asking Chieu through the Manager (`ASK <task>: full suite? <why targeted tests are not enough>`); the ask is non-blocking: work goes on, and the run starts when Chieu says yes; everyone else runs the test files they touched. A project may redefine this in `project.md`.
- A Developer whose diff touches `templates/` or text a `bin/` tool prints must, before HANDIN, run `grep -rl '<touched path or changed string>' tests/` and run every hit (goldens included), even test files it did not edit.
- Runner: `python3 tests/run_suite.py --receipt <dir> --if-changed <task base>`. Integration and promotion tasks and the sha the PO merges use `--tz` instead: nothing skipped, a full run (Chieu is asked, non-blocking; the merge item names a missing answer).
- Start it in the background and wait as in `process.md` → Safety → Suites. Never `pgrep -f` or `pkill -f run_suite`: it kills other agents' runs.
- Commit every fix before a run; never kill and restart one.
- Browser tests: never poll for a transient state (a stub stream that ends and reconnects shows `live` for milliseconds). Latch it with an init script, or wait for a state that stays; a wait's failure message names the page state.
- A stress or flake check runs whole test files or classes, never only the named tests.
- `--tz` sets `SQUAD_REQUIRE_CLAUDE=1`, so `test_po_inbox_mod` errors where `claude` is not on PATH (WSL, CI). Put `claude` on PATH for that run; the same error on main is not a regression.

## Standing decisions

Chieu, 2026-12-21, after the outside evaluation (`.scratch/squad-evaluation/spec.md`):

- Change the squad plugin only for a failure seen in product work (a scope outside this repo). New tickets here carry a `Seen in:` line naming that scope and its signal. Security fixes and crashes seen here are exempt and say so.
- A small lone scope runs as a pair (a Developer and one fresh reviewer, no Team Lead); every other scope keeps ADR 0030 (ADR 0048, Chieu, 2026-12-22). No more benchmark runs or model comparisons.
- Team changes, plan changes and closing a scope go ahead with a notice and an undo (ticket 07). Merge, push, deploy and a scope outside the agreed plan still ask.
- The GitHub repo stays public. Keep client and project names out of committed files.
