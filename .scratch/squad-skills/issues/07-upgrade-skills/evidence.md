
sha: f6158cb
## Behaviour

Code sha c66ca2c (base a572ea0).

`squad-process upgrade --check` on a scratch squad with a stale, a clash, an orphan, a current override and an add:

```
Skills: 5 squad copies: 3 need a decision
  sq-clash clash: the plugin now has a skill of your copy's name; keep: your copy, take: the plugin skill
    --resolve sq-clash=<keep | take>
  sq-orphan orphan: the plugin no longer has the skill your copy overrides; keep: your copy as an add, take: remove it
    --resolve sq-orphan=<keep | take>
  sq-stale stale: the plugin changed the skill your copy overrides (squad-base 00000000 -> 1f1bf704); keep: your copy, take: the plugin skill
    --resolve sq-stale=<keep | take>
exit 3
```

`--apply --yes` with keep, take, keep (stale, clash, orphan):

```
backup: <tmp>/.claude/squad-backups/x-process.local-2026-10-22.md
backup: <tmp>/.claude/squad-backups/x-skill-sq-clash-2026-10-22
| 2026-10-22 | skill sq-clash: clash squad copy backed up and removed | the PO chose take |
| 2026-10-22 | skill sq-orphan: orphan squad copy kept, squad-base dropped (now a squad add) | the PO chose keep |
| 2026-10-22 | skill sq-stale: stale squad copy kept, squad-base = 1f1bf704 | the PO chose keep |
exit 0
```

Beyond the table:

- A flagged copy whose frontmatter or a file cannot be read is `unhandled` (exit 2, nothing written).
- `keep` is refused when the kept copy would still not load (for example no `squad-roles`).
- A new plugin without `templates/squad/skills/` adds no Skills part, as the seam ignores the squad folder then.

Tests (in `tests/`, `python3 -m unittest <file>`):

| File | Result |
|---|---|
| `test_squadupgrade` | Ran 50, OK |
| `test_old_language_inventory` | Ran 2, OK |
| `test_squadskills` | Ran 11, OK |
| `test_squadscaffold` | Ran 5, OK |
| `test_squadruntime` | Ran 74, OK |
| `test_windows_safe` | Ran 14, OK |
| `test_utf8_helpers` | Ran 14, OK |
| `test_instructions` | Ran 16, OK |

No test newly skipped.

Scope of the checks:

- AC3 ("the seam no longer refuses") holds against the new plugin root, the one whose pin `--apply` writes. An open scope keeps its old runtime until `squad-process homes` moves it, as for rules.
- `--check` looks at stale, clash and orphan copies. A squad add with bad frontmatter or an unreadable file is not listed; the seam's own refusal names it.

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| AC1 | `test_squadupgrade` test_check_lists_flagged_copies_and_a_clean_folder_adds_no_decision, ok | `test_squadupgrade` ok; scratch copy of live overlay, `--check`: exit 0, unchanged | `squad-process upgrade --check`: 3 rows with `--resolve`, exit 3; clean folders exit 0, no decision |
| AC2 | `test_squadupgrade` test_apply_with_a_missing_choice_or_without_yes_writes_nothing (whole tree compared), ok | `test_squadupgrade` whole-tree test ok; probe broken copy: exit 2, unchanged | `--apply` missing choice, no `--yes`, bad choice: exit 3 or 2, `.claude` tree byte-identical |
| AC3 | `test_squadupgrade` test_keep_and_take_give_a_set_the_seam_accepts (`effective_set`, backups, log), ok | probes: `keep` CRLF+BOM and LF: only base line differs, seam exit 0; `take`: backup, removed | all `keep` / all `take`: table result, `skills dev` accepts, backups equal, rows in log |
| AC4 | `test_squadupgrade` test_a_skill_row_is_applied_when_the_pin_does_not_move, ok | `test_squadupgrade` same-pin test ok | same with `--new-pin` equal to the pin: rows applied and logged |
| AC5 | `test_squadupgrade` test_lists_a_proposed_skill_copy_with_why_and_body, ok | `test_squadupgrade` upstream skill test ok | `squad-process upstream`: proposed copy listed with why and body, others not |
| T1 | `git diff a572ea0 c66ca2c`: reuses `squadskills.classify`, same `--resolve` and `--yes` gate (C7), stdlib only | `git diff a572ea0 c66ca2c` against contract §9 and C7: conforms | not checked: technical, QA whitebox |
| T2 | grep hits and touched: 50, 2, 11, 5, 74 tests, all OK | `python3 -m unittest` on 7 files (grep hits and touched): 112 OK | `python3 -m unittest test_squadupgrade` 50 OK; other grep hits not run by me |
| T3 | `test_windows_safe` 14, `test_utf8_helpers` 14, `test_instructions` 16, all OK; no skip added | utf8, instructions, windows_safe in the 112 run ok; no `skip` added | not checked: technical, QA whitebox |

## QA blackbox

### QA blackbox: 07 Upgrade handles squad skill copies

Sha f6158cb (code c66ca2c), base a572ea0. `squad-process upgrade` and `upstream` on a `git archive` copy, SQUAD_* unset, scratch squads with their own plugin root and `--old-root`. No screens, no source or diff read.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| AC1 | live | `--check` with stale, clash, orphan, current override and add, pin moving and not; clean folders (none, empty, README, add plus current) | three rows with `--resolve` lines, exit 3; clean folders add no decision, exit 0 | pass |
| AC2 | live | `--apply` with no or a missing skill choice, a missing rule choice, no `--yes`, bad or unknown or repeated choice; whole `.claude` tree compared | exit 3 or 2, tree byte-identical | pass |
| AC3 | live | all `keep` and all `take`; then the `skills` command and the files | keep: only `squad-base` changed as in the table; take: folders removed, backups equal them; seam delivers; each row in `process-log.md` | pass |
| AC4 | live | the same with the pin not moving | rows applied, logged, second check exit 0 | pass |
| AC5 | live | `upstream` with proposed, local-only and rejected copies | lists the proposed copy with why and body only | pass |

Also tried: rule and skill choices together; CRLF and BOM kept by `keep`; a second `take` the same day gets its own backup; a symlinked skill folder (`take` removes the link only and backs up the content). `python3 -m unittest test_squadupgrade` (in `tests/`) 50 OK.

#### Verdict
PASS on f6158cb (code c66ca2c).

#### Follow-ups (no written AC broken)
1. A squad override that is a dangling link: `--check` exits 0 and lists nothing. With ticket 04 the seam refuses that entry; check after the merge that the refusal does not point at `upgrade --check` for it.
2. A flagged copy that cannot be read (no `SKILL.md`, non-UTF8, dangling file) is `unhandled`, exit 2, for `take` too, and blocks the whole apply until fixed by hand.

## QA whitebox

### QA whitebox: ticket 07, sha f6158cb (code ed591fc + c66ca2c, base a572ea0) — PASS

Checked in a clone of my own, SQUAD_* unset. Base contains 01's passed head 0fd5288.

#### Results
- AC1: stale, clash, orphan listed with `--resolve`, exit 3 (test). Live overlay and pin copied to a scratch squad with no skills folder: exit 0, nothing written.
- AC2: missing rule or skill choice, or no `--yes`: whole tree unchanged (test). A broken copy: exit 2, unchanged (probe).
- AC3: `keep` changes only the `squad-base` line, BOM and CRLF kept, the seam then accepts it; `take` backs up first and removes (a symlinked override loses the link only, its target stays).
- AC4, AC5: tests pass.
- T1: `squadskills.classify` reused, same `--resolve` and `--yes` gate (C7), `squadskills.py` not edited. Contract §9 matches (GOAL-3b).
- T2 + T3: 7 test files: 112 OK. No `skip` added.

#### Follow-ups (not blocking)
- `bin/squadupgrade.py` calls the private `sk._checked`.
- A run without `--yes` that has only skill rows still prints "pin moves to <same pin>".
- For 06: this branch lacks 04's `skill_names` change; the join should show `upgrade --check` on a broken `sq-` entry (exit 2 `unhandled`, no traceback).
