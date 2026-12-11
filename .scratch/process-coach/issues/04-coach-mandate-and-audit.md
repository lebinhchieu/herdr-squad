# 04 Process Coach rules: wider review, and the audit's 6 changes

Status: needs-triage
Blocked by: 02
Aim: Coach reviews rules and skills, removals first
Estimate: 4h
Depends on: 02

## Problem

The Coach only proposes token savings, and 1 of its 60 audited proposals removed anything (`goals/process-skills/answers/audit-coach-wpw.md`).

| # | Change | Rule |
|---|---|---|
| 1 | rule-reading table first; remove, merge, shrink before any add | ITER-18 / 7 |
| 2 | read `process-log.md` removals and refusals; refused idea needs new evidence and cites it | ITER-9 / 13 |
| 3 | named evidence sources; savings in $ | ITER-9 |
| 4 | plugin gap on 2nd sighting: ticket; stopgap carries `until: <ticket>` | ITER-15 |
| 5 | cap of 3 net plus 1,000 B; short form under $10 or 1 ticket | ITER-10, 6b |
| 6 | metric met while the plugin changed reads "unproven" | ITER-18 |

## Change

- `templates/squad/process/iterations.md`, `agents/process-coach.md`, `templates/squad/settings/process-coach.json`.
- Mandate (D2, D3): create, edit or remove for rules and skills; the Manager applies; no transcripts. A skill proposal is a `<squad>/skills/` folder text (contract skills.md 3) under `## Skill proposals`; a new skill only if it clears the E6 checks.
- Cost in $: the Coach rules name `squad-report <scope> --no-html --quiet` (works on an open scope).
- Settings: allow `Bash(squad-report:*)`, `Bash(squad-process skills:*)`; deny list not weakened.
- `until:`: `bin/squadrules.py` adds it to the overlay attributes; lint errors when it is not the last attribute line; it is not part of the composed body. ITER-14 says to write it last.
- Card (not rule bytes): through 0.12.x the Coach is written `token-coach` in any overlay or skill `roles:` it proposes (ADR 0039).
- Byte payment (M13): drop the Coach from FILE-11; move START-17's and ITER-8's how-to lists to the card; merge the ITER-7 / ITER-13 overlap; tighten Manager wording in ITER-6, 10, 15. No SAFE rule loses the Coach.

## Byte measure

Fixture: `team: tech-lead, qa-white, qa-black`, `qa: full`, empty `process.local.md`; `squad-process compose <role> --squad-dir <fx> --home <fx>/<home> --agent x --now 2026-12-10T00:00:00Z --out f; wc -c f`.

| Role | Home | At 01 head 939ab55 |
|---|---|---|
| manager | scopes/s | 48,527 |
| manager | goals/g (`goal.md` only) | 55,962 |
| token-coach | scopes/s | 4,936 |

After-measure uses role `process-coach` for the Coach row.

## AC

Business (`tasks/ba-ac.md`): M1-M13.
- AC1: each of the 6 rows is in the composed text of its role; `evidence.md` quotes each.
- AC2 (M13): the three sizes above are each at most the base numbers; `evidence.md` quotes before and after. If they cannot be, `BLOCKED` with the numbers; do not raise a test limit.
- AC3: `permissions.deny` keeps every entry of the base sha; no new `allow` writes outside the report folder, proposals files and `/tmp`.
- AC4: an overlay with `until:` last passes lint and its composed rule lacks the line; before `why:` it fails lint; the same file with `until:` last passes lint on the 0.11.8 engine.
- AC5: `squad-process lint` passes; touched tests, `grep -rl 'ITER-\(6\|7\|8\|9\|10\|13\|14\|15\|18\)' tests/` hits, `test_sizes`, `test_dev_rules_size`, `test_templates`, `test_squadrules`, `test_windows_safe`, `test_utf8_helpers`, `test_instructions` pass; `evidence.md` has `## Changelog lines`.

## Comments
