# 0047: Plugin work cites a failure seen in product work

Status: accepted (Chieu, 2026-12-21, evaluation answer 5).

## Context
Of $1,783 spent across 103 scopes to 2026-12-21, $710 (40%) went to the squad plugin itself (`.scratch/squad-evaluation/spec.md`). The rule set grew while cost per task stayed flat.

## Decision
- A change to the squad plugin needs a `Seen in:` line that names a product scope (a project that is not this repo) and its signal there: a report number, a watchdog log line, an inbox item or a return.
- The Process Coach's plugin proposals carry that line ([ITER-9]). One without it goes under `## Backlog`, not to the PO.
- New tickets in this repo carry it too (project `CLAUDE.md`, "Standing decisions").
- Exempt, and the ticket says so: a security fix, a crash seen in this repo, and the evaluation's tickets 01-05 (found by a code read).
- Rejected: a fixed share of spend (hard to measure per change); no limit (status quo).

## Consequences
- Known annoyances seen only while building the plugin wait until a product squad hits them.
- Squad-repo scopes still run, but their tickets start from a product signal.
