# Evidence 10: promote the goal's decisions into the project docs

## Behaviour
Docs only, from base d8884cb. The 9 items of `goals/process-skills/promote.md` are applied with its wording.

| Item | File | Where |
|---|---|---|
| 1 | CONTEXT.md | **Process Coach** entry and its `_Avoid_` |
| 2 | CONTEXT.md | **Rule** entry: the `skill:` line |
| 3 | CONTEXT.md | new **Process skill** entry, after **Rule ID** |
| 4 | CONTEXT.md | **Composed rules** entry |
| 5 | CONTEXT.md | **Overlay** entry: `until:` |
| 6 | CONTEXT.md | **Retro** entry |
| 7 | docs/adr/0038-squad-process-skills.md | bullet "Rules stay attached", after "Move test" |
| 8 | docs/adr/0038-squad-process-skills.md | the refusal bullet under Consequences |
| 9 | docs/adr/0041-process-coach.md | two bullets after "An overlay stopgap's" |

- AC2: `git diff --name-only d8884cb` lists `CONTEXT.md`, ADRs 0038 and 0041 and this file. `cd tests && python3 -m unittest test_instructions`: 16 tests OK. The two files `grep -rlE "0041|docs/adr|stale override" tests/` hits, `test_squad_spawn test_coach_alias`: 144 tests OK.
- P1, each `shared/decisions.md` bullet (items 8 and 9 added by the Tech Lead for the gaps):

| Bullet | Home |
|---|---|
| Skill owner, names, targeting (D1, N1, F1) | ADR 0038 Decision |
| ITER-6 to ITER-10 stay the Coach's | ADR 0041 (item 9) |
| Rule-to-skill pointers | ADR 0038, "Rule to skill" |
| Changelog v43 | ADR 0041 (item 9) |
| Refusal exit 2 | ADR 0038 (item 8) |
| Rules stay attached | ADR 0038 (item 7) |
| Version 0.12.0, alias, Coach rename | ADR 0041 |
