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

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `squad-process compose process-coach` and `manager`: the 6 rows quoted in `## Behaviour` | composed Coach and Manager rules read | M1-M13 on composed rules and card: pass |
| AC2 | bytes 48,527 to 48,475, 55,962 to 55,910, 4,936 to 4,894; `test_dev_rules_size`, `test_sizes` OK | same fixture: 48,475, 55,910, 4,894 | 48,527 to 48,475; goal Manager to 55,909; Coach to 4,894 |
| AC3 | diff of `process-coach.json`: two allow lines, deny untouched | deny identical to base; two new allows (Tech Lead FINAL 04) | spawn settings: two new allows, deny kept |
| AC4 | `until:` last lints 0 and composes without it; before `upstream:` exit 1; 0.11.8 engine 0; `test_until_is_the_last_attribute_line` | by hand, same results | last, before `upstream:`/`why:`, 0.11.8: pass |
| AC5 | `squad-process lint` 0; 360 tests OK in the 15 listed files; `## Changelog lines` present | 14 files OK, none skipped | - |

## QA whitebox

### QA whitebox: ticket 04 (Process Coach mandate and the audit's 6 changes)

Sha `6d13d92` (base `77742be`). Detached worktree. **Verdict: PASS**. AC3 ruled by the Tech Lead (FINAL 04): the entries the Change names; narrowing is a follow-up in `tasks/backlog.md`.

#### Checks
| AC | Result |
|---|---|
| AC1 | `squad-process compose process-coach` / `manager` read: ITER-7 (rule-reading table first, removes, merges and shrinks before adds, sources, "Savings in $", short form), ITER-8 (saving in $), ITER-9 (process-log removals and refusals, release notes, cited), ITER-10 (3 net, 1,000 B), ITER-13/14/15 (2nd sighting, `until: <ticket>`), ITER-18 ("unproven"). Each row of the evidence table found in the text |
| AC2 | My fixture (`team: tech-lead, qa-white, qa-black`, `qa: full`, empty `process.local.md`, plugin-root = the worktree): manager 48,475, goal manager 55,910, process-coach 4,894. Same as the Developer. Against 02's passed bytes (48,485 / 55,920 / 4,914) all three are lower; against the ticket's base (48,527 / 55,962 / 4,936) lower too. No test limit changed |
| AC3 | Ruled PASS (Tech Lead FINAL 04). `permissions.deny` identical to base (10 entries, compared by JSON). `allow` gains exactly `Bash(squad-report:*)` and `Bash(squad-process skills:*)`. Both are prefix wildcards: `squad-report --out DIR` and `squad-process skills ... --out DIR` take any folder; `sk.copy` (`bin/squadskills.py:395`) `rmtree`s an existing `<out>/<skill>` before copying (`bin/squadrules_cli.py:125`). The default `--out` of `squad-report` is `<home>/report`. Deny has no Bash entry for either |
| AC4 | By hand: overlay `add` with `why`, `upstream`, `until: 12` lints exit 0, composed rule has no `until` line; `until:` before `upstream:` gives `until: must be the last attribute line of SQ-1`; empty `until:` gives `has an empty until:`; the until-last file lints exit 0 on the 0.11.8 engine (`git archive c8ea7a8`) |
| AC5 | `squad-process lint` exit 0. Run, all OK, none skipped: test_coach_alias 5, test_rules_contract 18, test_rules_wording 31, test_sizes 8, test_small_files_equivalence 2, test_squad_spawn 137, test_utf8_helpers 14 (the ITER grep hits); test_dev_rules_size 9, test_templates 8, test_squadrules 50, test_windows_safe 14, test_instructions 16; also test_squadupgrade 50 and test_squadskills 19 (overlay emit). `## Changelog lines` present |
| Cost in $ | `squad-report process-coach --no-html --quiet --out <tmp>` on this open scope: exit 0, `data.json` has `cost_usd` per role |

#### Follow-ups (not blocking)
1. A `remove` op cannot carry `until:` (`remove takes only why: and upstream:, got until`, `bin/squadrules.py:633`). ITER-14 only names stopgaps as adds. No AC names a remove stopgap (SQ-29).
2. M11 says a change to a plugin skill is a plugin proposal, not an overlay op; the card says only "Edit: the SKILL.md change". For QA blackbox and the BA.
3. BA M2 names "the plugin changelog" as a source; the rules say "plugin release notes" (the evidence explains the `processlint` word). Same sense.

## QA blackbox

### QA blackbox, ticket 04, sha 6d13d92: PASS

Setup: own detached checkout of 6d13d92; scratch squad `s` (pin 0.11.9 6d13d92) and `b` (pin 77742be, the base); stub `herdr` and `claude`. Rule and card text read as `squad-process rule`, `squad-process compose process-coach` and the delivered card; permissions read from a real `squad-spawn` run's `roles/<name>.settings.json`. No UI, so no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| M1 | live | read the delivered card | description and stance: review how rules and skills worked and token spend; propose create, edit or remove; "You never change anything yourself; the Manager decides and applies" | pass |
| M2 | live | composed Coach ITER-7; spawn settings | ITER-7 lists `squad-usage`, `usage-events.jsonl`, `messages.jsonl`, iteration and summary files, `roster.md`, `process.local.md`, `report/data.json`, `process-log.md`, earlier `*.coach.md`, plugin release notes, `squad-process rule\|skills`; "no transcripts". Settings: allow `squad-usage`, `squad-report`, `squad-process rule/who/skills`; deny `Read(~/.claude/projects/**)` and `~/.claude-2/projects/**`. File sources need no allow entry (plain reads) | pass |
| M3 | live | ITER-7; `squad-report sc --no-html --quiet` in an open scratch scope | rule names that command and "Savings in $"; settings allow `Bash(squad-report:*)`; the command exits 0 and writes `report/data.json` | pass |
| M4 | live | ITER-7 | rule-reading table first (ID, metric, baseline, reading, in force yes/no, verdict keep/remove/unproven), then removes, merges, shrinks before adds | pass |
| M5 | live | ITER-9 | read `process-log.md` removals and refusals and release notes; a refused or removed idea returns only with new evidence, cited | pass |
| M6 | live | ITER-18 | a rule's metric is "a `squad-usage` or `squad-report` number" | pass |
| M7 | live | ITER-13, 14, 15; lint | 2nd sighting cites both; stopgap ends with `until: <ticket>`; Manager files plugin items as drafts in `tasks/`; `until:` last: lint exit 0 and the composed `SQ-1` rule shows body only; `until:` before `upstream:` or before `why:`: exit 1 "until: must be the last attribute line"; until-last lints exit 0 with the 0.11.8 engine | pass |
| M8 | live | ITER-10 | at most 3 net (edit 0, removals free), at most 1,000 B, log row with bytes before and after | pass |
| M9 | live | ITER-7, ITER-6b | "Under $10.00 or 1 ticket: table, at most 1 proposal, plugin items; say so on top"; ITER-6b still spawns the Coach at every close | pass |
| M10 | live | ITER-18 | reading notes if the rule was in force here and any plugin change; "unproven ... never counts" | pass |
| M11 | live | card `## Skill proposals` | create (`sq-` name, squad-roles, squad-when, full SKILL.md, B1-B5), edit, remove (folder; plugin skill gets `squad-roles: none`), rename = remove plus create, `squad-process skills` listing, "use not observable" | pass |
| M12 | live | settings of a spawn, base against this sha | `diff` of all permission entries: only `Bash(squad-report:*)` and `Bash(squad-process skills:*)` added; every deny entry kept; Write/Edit of `process.local.md`, `settings/**` denied as before | pass |
| M13 | live | `compose` on the same scratch squad, 939ab55 against 6d13d92 (fixture of the ticket) | manager 48,527 to 48,475; goal Manager 55,961 to 55,909; Coach 4,936 to 4,894; plugin `squad-process lint` exit 0 | pass |
| AC3, AC5 tests | not mine | | QA whitebox | n/a |

#### Follow-ups (no AC broken)
- M4 "None is allowed, with a reason" and M6 "or the rule names the role that reads it" are not written in the rules. Neither is forbidden.
- M11 "a change to a plugin skill is a plugin proposal" is only implied (ITER-9 sends tool and card findings to `## Plugin proposals`).
- The Coach's Write/Edit to `<squad>/skills/**` is not in the deny list (as on base): it is stopped only by having no allow entry.
- Ticket 04 AC4 says an overlay with `until:` "before `why:` fails"; it fails before `upstream:` too, which is the stricter reading and what the evidence shows.
