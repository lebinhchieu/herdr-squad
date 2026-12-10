# Evidence 04: Coach mandate and the audit's 6 changes
## Behaviour
- Files: `iterations.md` (ITER-6, 7, 8, 9, 10, 13, 14, 15, 18), `files.md` (FILE-11 loses the Coach), `starting.md` (START-17 now points at ITER-7), `agents/process-coach.md` (mandate, waste list, skill-proposal how-to, names line), `settings/process-coach.json`, `bin/squadrules.py` (`until`), `tests/test_squadrules.py`.
- AC1, the 6 rows in the composed Coach text (`squad-process compose process-coach`):

| # | Where | Words |
|---|---|---|
| 1 | ITER-7 | "a rule-reading table first (...verdict keep/remove/unproven), then proposals, removes, merges and shrinks before adds" |
| 2 | ITER-9 | "read the `process-log.md` removals and refusals and the release notes: a refused or removed idea returns only with new evidence, cited" |
| 3 | ITER-7, 8 | sources list incl. `report/data.json`, `squad-report <scope> --no-html --quiet`; "Savings in $"; ITER-8 "the saving in $" |
| 4 | ITER-13, 14, 15 | "A plugin item seen again ... cites both"; "ends with the attribute line `until: <ticket>`"; Manager: "one seen twice is a ticket and its stopgap carries `until: <ticket>`" |
| 5 | ITER-10, 7 | "at most 3 net proposals ... at most 1,000 B"; "Under $10.00 or 1 ticket: table, at most 1 proposal, plugin items" |
| 6 | ITER-18 | "A metric met while the plugin changed reads "unproven" and never counts" |

  ITER-8's waste list and START-17's steps moved to the card; ITER-7 and ITER-13 no longer both say what to read. "changelog" is written "release notes" because `processlint` flags the word as history.
- AC2, bytes (fixture and command of the ticket):

| Role | Home | Base 939ab55 | After |
|---|---|---|---|
| manager | scopes/s | 48,527 | 48,475 |
| manager | goals/g | 55,962 | 55,910 |
| process-coach | scopes/s | 4,936 | 4,894 |

  No limit changed; `test_dev_rules_size`, `test_sizes` pass.
- AC3: `permissions.deny` untouched (diff shows only two new `allow` entries: `Bash(squad-report:*)`, `Bash(squad-process skills:*)`; `squad-report` writes only the scope's report folder).
- AC4, `until:`: overlay `add SQ-1` with `why`, `upstream`, `until: 12`: `squad-process lint` exit 0 and the composed rule is `## SQ-1 Stop gap [squad: added]` + body, no `until`. With `until:` before `upstream:`: `process.local.md:1: until: must be the last attribute line of SQ-1`, exit 1. The until-last file lints exit 0 with the 0.11.8 engine (`git archive c8ea7a8`). Test: `ParseTest`-neighbour `test_until_is_the_last_attribute_line` in `tests/test_squadrules.py`.
- AC5: `squad-process lint` exit 0 on the plugin rules. Run (PYTHONPATH=bin:tests): `test_rules_contract test_utf8_helpers test_rules_wording test_architect_handoff test_session_lookup test_small_files_equivalence test_squad_path_guard test_coach_alias test_sizes test_squad_spawn test_dev_rules_size test_templates test_squadrules test_windows_safe test_instructions`: 360 tests OK.

## Changelog lines
- The Process Coach reviews rules and skills, removals first: rule-reading table, history check, plugin gap ticket on the 2nd sighting, `until:` stopgaps, cap of 3 net and 1,000 B, short form, "unproven" metrics.
- An overlay rule may end with `until: <ticket>`; lint requires it last; the composed rule drops it.
