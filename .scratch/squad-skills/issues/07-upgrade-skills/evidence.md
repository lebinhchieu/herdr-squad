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
