# Squad evaluation: five fixes, a benchmark, and Chieu's four decisions

Status: done

Raised by Chieu, 2026-12-21, from the outside evaluation (`~/workspace/chat/squad-evaluation.html`, score 6/10).

## Problem

The squad ships real work, but it costs too much to coordinate, and nothing shows it beats one session.

| Signal | Value | Source |
|---|---|---|
| Coordination share of cost (Manager, Team Lead, Coach) | 8% Oct, 20% 1-20 Nov, 28% from 21 Nov | 103 scope reports |
| Developer share of cost | 53% Oct, 32% from 21 Nov | same |
| Cost per listed task | $2.97, $2.82, $2.90: flat | same |
| Agent time | 62% idle, 26% blocked, 9% working | same |
| Hand-ins with no readable commit | 235 of 2,123 | messages.jsonl, all squads |
| Squad work on itself | $710 of $1,783 (40%) | scope reports |

It also found five defects in code and rules, each read in the source (tickets 01-05).

## Chieu's answers (2026-12-21)

| # | Question | Answer |
|---|---|---|
| 1 | What to prepare first | Spec and tickets for the five fixes and the benchmark |
| 2 | Public repo | Stays public (Chieu, 2026-12-21, second answer) |
| 3 | Light team | Decide after the benchmark (ticket 09) |
| 4 | Routine gates | Team, plan and scope close go ahead with a notice and undo (ticket 07) |
| 5 | Self-work | Only changes that cite a failure seen in product work (ticket 08) |

## Plan

```diagram Order
01-05 fixes, in parallel
▼
one release: plugin 0.12.6
▼
07, 08 ADRs and rule text
▼
06 benchmark (runs on 0.12.6)
▼
09 light team decision
```

## Tickets

| # | Ticket | Size | Blocked by |
|---|---|---|---|
| 01 | A verdict on an unknown sha does not count | S | none |
| 02 | A nudge that failed to send is due again | S | none |
| 03 | The Manager's `git merge` needs a passed sha | S | none |
| 04 | Size rules agree with ADR 0030 and 0036 | S | none |
| 05 | Respawn waits while a subagent runs | M | none |
| 06 | Benchmark: one session vs pair vs squad | L | 01, 02, 03, 04, 05 |
| 07 | Team and plan changes go ahead with a notice | S | none |
| 08 | Squad self-work cites a product failure | S | none |
| 09 | Decide the light team | S | 06 |

## Release

Tickets 01-05 ship together as plugin 0.12.6 with changelog v49 (the next numbers after 0.12.5 and v48; take the next free ones if main moved). The last of them to merge does the bump.

## ADR conflicts

- Ticket 07 overrides part of ADR 0035 ("any team, plan or scope change still ask"). It needs a new ADR.
- Ticket 09 may override ADR 0030 (the Team Lead is always on the team). That is why it waits for the benchmark.
- Ticket 03 keeps ADR 0035's rule that a merge asks Chieu, and adds a machine check under it.

## Out of scope

- Ideas 3-5 from the evaluation (commands for task state, a next-step dispatcher, a real-run gate). Re-raise after the benchmark, and only with a product failure behind them (ticket 08).
- Making the repo private, moving `.scratch/` or rewriting history: the repo stays public.

## Comments
- 2026-12-22: tickets 01-09 done. Chieu asked for ideas 3 and 4 in chat: built as ADR 0050 and ADR 0051. Idea 5 (a real-run gate) is still out.
