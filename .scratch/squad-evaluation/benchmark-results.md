# Benchmark results (ticket 06), 2026-12-21

Six passed product tickets (3 S, 3 M, one backend repo) built again by A one session and B a Developer plus one fresh
reviewer, compared with C the full squad's real run (history). One blind judge pass scored each diff against the AC.
Full results, with ticket names, stay in the product squad's folder (Chieu's answer 4).

| Arm | Cost, 6 tickets | AC missed | High defects | Medium defects |
|---|---|---|---|---|
| A one session | $4.57 | 12 | 2 | 6 |
| B pair | $11.92 | 5 | 0 | 4 |
| C full squad | $29.15 (task) / $21.45 (scope share) | 5 | 0 | 2 |

- B vs C: 59% cheaper (44% against the scope share), the same AC count, no high defects. On the 3 S tickets B equals C on
  every count; on the 3 M tickets B left 2 more medium defects.
- A vs B: cheapest, but misses more than twice the AC and leaves 2 high defects on S tickets. Not a candidate.
- Spend: $20.31 of the $100 cap.

Limits: 6 tickets and one judge pass; C ran on older plugins and includes coordination; the squad's merged tests were not
run on the arms' commits. A and B built from the finished tickets, some with the squad's design notes and one with two
rework findings, so B's cost leaves out planning. No arm read the squad's solution (tool calls checked).

Reading for ticket 09: the pair matches the squad on small tickets at about a third of the cost; the squad's edge shows
only on medium tickets, and it is small.

Closed 2026-12-22 (Chieu): no more runs or comparisons; the models have changed since. Outcome: ADR 0048.
