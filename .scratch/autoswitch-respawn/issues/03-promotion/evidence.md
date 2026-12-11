# Evidence: 03 03 Promotion: glossary and decision record

## Behaviour

Docs sha `6cb7e2c`, base `0ce844b`. Docs only, nothing runs differently: `CONTEXT.md` gains **Switch by respawn** after **Lazy respawn**, and `docs/adr/0041-account-switch-by-respawn.md` records the decision (relates to ADR 0033 and 0012).

How to check: `git diff 0ce844b 6cb7e2c`. Copies of both files (REV-15): scope folder `evidence/03/`.

Tests: none to run. `grep -rl -e 'CONTEXT\.md' -e 'docs/adr' tests/` hits only `tests/fixtures/board/t28/04.md` (fixture text); no `bin/`, template or printed text changed. No full suite for the Developer (Tech Lead's).

Ticket `Status:` stays `ready-for-agent` (Manager's answer: done only once merged).

## Review

Fresh-context review (sonnet, high) of `0ce844b..bc02034`, against `cautoswitch` and `design.md`; table in `## Checks`. No blocking findings. Fixes in `6cb7e2c`.

| # | Finding | Outcome |
|---|---|---|
| 1 | "`cautoswitch` verifies it" overstates: nothing checks the notes are fresh | fixed: ADR says what `squad-respawn` and `cautoswitch` each check |
| 2 | ADR left out two not-asked causes (unknown state, failed prompt) | fixed |
| 3 | ADR status line names no one and no date, unlike 0040 | not changed: same as 0033 and 0012 |

Deviation from the first `promote.md`: the glossary says "a `cswitch` resume" unbolded, since **Resume** already means `squad-start --resume` of a Manager (Tech Lead agreed and updated `promote.md`).

## Checks

| AC | Dev: test or capture | QA whitebox: check | QA blackbox: check |
|---|---|---|---|
| T1 | `git diff --name-only 0ce844b 6cb7e2c`: `CONTEXT.md`, `docs/adr/0041-account-switch-by-respawn.md` only | - | - |
| T2 | `grep -n -e '^## ' -e '^Status' -e Alternatives docs/adr/0041-*.md`: Status, Context, Decision, "0033 and 0012 stand", Consequences, Alternatives rejected (0040's layout) | - | - |
| T3 | fresh-context review against `cautoswitch` and design.md: no blocking findings, wording fixes in `6cb7e2c` | - | - |
| T4 | `cmp` of both files against the copies in scope `evidence/03/`: identical | - | - |
