## Behaviour

Code sha aee9b87 (base: 04's head 2222495 merged with 03's passed head 657a943).

`squad-process lint --squad-dir` on a scratch squad: `sq-probe` (`squad-when: design = yes`, cites `[REV-99]`), `sq-lone` (no pointer), an overlay `add` SQ-1 with `skill: sq-probe` and SQ-2 with `skill: sq-gone`:

```
skills/sq-probe/SKILL.md:9: [REV-99] cites a rule that does not exist
SQ-2: skill: sq-gone: the body does not name `sq-gone`
SQ-2: skill: sq-gone: no such skill
warning: SQ-1: skill: sq-probe: squad-when `design = yes` is narrower than the rule's when: `always`
warning: sq-lone: no rule points at this skill
exit 1
```

`bin/squad-process lint` on the repo as built: no output, exit 0, both with `SQUAD_DIR` unset and with this squad's.

AC5 `replace` cases, on a `git archive` copy of the repo where CLOSE-1 has `skill: sq-probe` (`squad-roles: all`), the squad adds `sq-other` (`squad-roles: token-coach`), and the overlay replaces CLOSE-1:

```
--- (a) no skill:, body without the name
CLOSE-1: skill: sq-probe: the body does not name `sq-probe`
warning: sq-other: no rule points at this skill
exit 1
--- (b) no skill:, body with the name
warning: sq-other: no rule points at this skill
exit 0
--- (c) skill: sq-other
CLOSE-1: skill: sq-other: the skill does not reach manager (squad-roles: token-coach)
warning: sq-probe: no rule points at this skill
exit 1
```

How it behaves:
- An `[ID]` error in a squad skill file starts with `skills/<name>/...`, relative to `<squad>`; a plugin skill file starts with `templates/squad/skills/...`.
- An L9 error names the rule ID and the skill (effective rules carry no file or line).
- An overlay `replace` with no `skill:` keeps the plugin's skill and takes the overlay's body, so a body without the backticked name fails.
- A legacy squad (no `process.local.md`) gets L9 against the plugin skill set only, as delivery does.
- When the overlay cannot be applied (a stale hash), lint prints `warning: rule skill: lines not checked: <reason>`.
- Warnings are as the Tech Lead fixed them (`ANSWER 05`): none for a `squad-roles: none` skill.

Also on this branch: the AC5 line of the 04 ticket copied from the scope folder (Team Lead `DECISION 05`), and the Warnings bullet of the 05 ticket.

Tests (run in `tests/` with `python3 -m unittest`):

| Run | Result |
|---|---|
| the 12 `grep -rl 'squadrules\|squadskills\|squad-process lint' tests/` hits | Ran 231, OK |
| `test_windows_safe`, `test_utf8_helpers`, `test_instructions` | Ran 44, OK |

No test is newly skipped.
