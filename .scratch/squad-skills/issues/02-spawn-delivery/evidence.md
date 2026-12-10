## Behaviour

Code sha 48c2940 (base a572ea0).

`squad-spawn dev demo-1 --scope a --dry-run` on a scratch composed squad with `skills/sq-probe` and a project skill of the same name, runtime not materialised:

```
would deliver skills: sq-probe
warning: skill 'sq-probe' also exists in <tmp>/.claude/skills; that one wins the name, the delivered copy gets a prefixed name
exit 0
```

Nothing was written (the scope folder still holds only `scope.md`). With no skill to deliver the `would deliver skills:` line is left out.

Tests on 48c2940 (the other grep hits ran on 1ecc3b1; 48c2940 only renames a read variable and tightens the AC6 assert):

| Run | Result |
|---|---|
| `python3 tests/test_squad_spawn.py` | Ran 132, OK |
| `unittest discover -p test_windows_safe.py` | Ran 14, OK |
| `unittest discover -p test_utf8_helpers.py` | Ran 14, OK |
| `unittest discover -p test_instructions.py` | Ran 16, OK |
| `unittest discover -p test_squad_watchdog.py` (1ecc3b1) | Ran 121, OK |
| `grep -rl 'squad-spawn' tests/` test files plus `test_squadskills.py`, one file at a time | all OK |

No test is newly skipped.

### After QA whitebox return 1 (T3)

Code sha 31b9a87. The new test class had taken `PinnedBaseEngineTest`'s `skipUnless` guard; the guard is back on its class. `bin/` is unchanged since 48c2940.

| Run | Result |
|---|---|
| `python3 tests/test_squad_spawn.py` | Ran 132, OK |
| `SpawnSkillsTest PinnedBaseEngineTest` on a `--depth 1` clone (no base sha) | Ran 8, OK, 1 skipped (the old pinned-engine test, as on base) |
