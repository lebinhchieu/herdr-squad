## Behaviour

Code sha 50d4b6c (base a572ea0, ticket 01's passed head); the later commit changes one test string and this file.

`squad-process lint --squad-dir` on a scratch squad with `skills/sq-gone` (a dangling link) and `skills/sq-long` (301 B description, a `squad-role` typo):

```
skills/sq-gone: not a skill folder (a file or a dangling link)
skills/sq-long: description and when_to_use are 301 bytes, over 300
skills/sq-long: no squad-roles
skills/sq-long: unknown key squad-role
skills/sq-long: no squad-why
skills/sq-long: squad-upstream must be proposed | local-only | rejected, got ''
exit 1
```

`squad-process skills dev` on the same squad, no `--dry-run`; `--out` was not created:

```
sq-gone: not a skill folder (a file or a dangling link)
sq-long: bad frontmatter: no squad-roles
exit 2
```

`bin/squad-process lint` on the repo as built: no output, exit 0. The same with `--squad-dir` on a copy of this squad's `process.local.md` and `settings/`: exit 0.

A missing `when_to_use` passes (it is optional); an empty or multi-line one fails (AC2 as the Tech Lead fixed it; `test_lint_writing_checks_read_prose_not_code` lints such a skill clean).

Tests:

| Run | Result |
|---|---|
| `python3 tests/test_squadskills.py` | Ran 16, OK |
| `python3 tests/test_squadrules.py` (the other grep hit) | Ran 46, OK |
| `python3 tests/test_windows_safe.py` | Ran 14, OK |
| `python3 tests/test_utf8_helpers.py` | Ran 14, OK |
| `python3 tests/test_instructions.py` | Ran 16, OK |

No test is newly skipped; the dangling-link part of the AC6 test is left out, not skipped, where symlinks are not allowed.
