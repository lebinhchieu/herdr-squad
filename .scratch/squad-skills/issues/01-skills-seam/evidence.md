## Behaviour

Code sha e825a20 (base c8ea7a8).

`squad-process skills dev` on a scratch squad holding `skills/sq-probe`:

```
sq-probe	squad	13
total	1	13
exit 0
```

The same copy with `squad-base: 00000000` and no plugin skill of that name:

```
sq-probe: orphan, the squad copy has a squad-base but the plugin has no such skill; run `squad-process upgrade --check`
exit 2
```

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadskills.py` | Ran 10, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK (failed on base) |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |
| `python3 -m unittest discover -s tests -p test_squad_watchdog.py` | Ran 121, OK |
| `python3 -m unittest` in `tests/` (all of `tests/`, a superset of the T2 grep hits) | Ran 2167, 1 failure, 5 skipped |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_squadinbox` (in `tests/`) | Ran 59, OK |

The one failure was `test_squadinbox` `test_no_pyc`: it found the `bin/__pycache__` that the same run's imports had written. With that folder removed, the file passes. The diff adds no skip.

The 2167-test run came from an empty module list, so unittest discovered everything. It is not the suite owner's final-sha run: no `run_suite.py`, no receipt.

### After QA blackbox return 1 (AC11)

Code sha baac23f. A dangling symlink in a skill folder now exits 2 in the dry run and the real run, writes nothing, and names the skill and the file.

| Run | Result |
|---|---|
| `python3 -m unittest discover -s tests -p test_squadskills.py` | Ran 11, OK |
| the 24 test files that are touched or grep `squadskills`, `squadrules_cli` or `squad-process`, the three guard files among them | Ran 665, OK |
