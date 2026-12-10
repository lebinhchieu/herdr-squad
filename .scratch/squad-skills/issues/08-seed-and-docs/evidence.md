## Behaviour

Code sha eea2bdd (base a572ea0, ticket 01's passed head).

`squad-process scaffold` on an empty temp folder, then lint and the seam on it:

```
created skills/README.md
squad-process lint --squad-dir <squad>: exit 0
squad-process skills dev ... --dry-run: total	0	0, exit 0
```

A second scaffold keeps an edited README (`test_squadscaffold`, never-overwrites test).

The upgrade skill's wording was checked against ticket 07's `bin/squadupgrade.py` (branch `plugin-dev-skills-base-5`, read only, not merged here).

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadscaffold.py` | Ran 5, OK |
| `python3 tests/test_squad_start.py` | Ran 49, OK |
| `python3 tests/test_squad_spawn.py` | Ran 125, OK |
| `python3 tests/test_promotion_0_6_0.py` | Ran 3, OK |
| `python3 tests/test_old_language_inventory.py` | Ran 2, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |
| `python3 tests/test_dev_rules_size.py` | Ran 9, OK |
| `python3 tests/test_squadcompose.py` | Ran 44, OK |
| `bin/squad-process lint` | exit 0 |

No test added or newly skipped; two `test_squadscaffold` tests are extended.
