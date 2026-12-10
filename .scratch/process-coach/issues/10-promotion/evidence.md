# Evidence 10: promote the goal's decisions into the project docs

## Behaviour
Docs only, from base d8884cb. The 7 items of `goals/process-skills/promote.md` are applied with its wording.

| Item | File | Where |
|---|---|---|
| 1 | CONTEXT.md | **Process Coach** entry and its `_Avoid_` |
| 2 | CONTEXT.md | **Rule** entry: the `skill:` line |
| 3 | CONTEXT.md | new **Process skill** entry, after **Rule ID** |
| 4 | CONTEXT.md | **Composed rules** entry |
| 5 | CONTEXT.md | **Overlay** entry: `until:` |
| 6 | CONTEXT.md | **Retro** entry |
| 7 | docs/adr/0038-squad-process-skills.md | bullet "Rules stay attached", after "Move test" |

- AC2: `git diff --name-only d8884cb` lists `CONTEXT.md`, the ADR and this file. `cd tests && python3 -m unittest test_instructions`: 16 tests OK.
