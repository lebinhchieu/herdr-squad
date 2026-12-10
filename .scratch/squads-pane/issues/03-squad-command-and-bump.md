# 03 /squad for the session's squad, and the version bump

Status: ready-for-agent
Spec: `.scratch/squads-pane/spec.md`
Blocked by: 02
Aim: /squad lists only the session's own squad
Estimate: 1h 30m
Depends on: 02
Files: `hooks/squads/`, `hooks/register.tsx`, `tests/` for the mod, `.claude-plugin/plugin.json` and every file `grep -rn '0.11.9' .` names (version bump), `CHANGELOG` if the repo has one

## Problem

`/squads` lists every squad of the repo. Chieu wants `/squad` to open the same pane for the session's own squad only. A plain session (no `SQUAD_DIR`) is not supported.

```text
/squads        all squads, goals, scopes
/squad         squad of this session only
/squad (plain) one line: use /squads
```

## Change

- `hooks/squads/actions.ts`: register a second command `squad` ("List this session's squad: goals, scopes, next step"). `command.run { command: 'squad' }` opens the same pane with a new `squad: string | null` field in the ui state (bump its `shape` key, as the code does for other shape changes); `/squads` sets it to null. The squad name is the last part of `SQUAD_DIR` (how po-inbox's `homeOf` reads the environment: reuse that).
- `cliArgv` adds `--squad <name>` (squad-tree already supports it) when set. The pane title reads `Squad: <name>`; with one squad the list needs no squad row, but keep the existing screens: a one-squad tree is what `squads.test.tsx` fixtures already show.
- No `SQUAD_DIR` in the session: no pane; a one-line notice `/squad works in a squad session. /squads lists every squad.` (use the existing notice path).
- Version bump (SQ-5): `0.11.9` to `0.11.10` in `.claude-plugin/plugin.json` and each other file `grep -rn '0.11.9'` finds (base is already 0.11.9, TL correction; the changelog v41 block is the process-coach goal's: add a short v42 note only if a changelog entry is needed, else leave it), with the pin text rules in mind: do not edit any `plugin.pin`, `scope.md` or `_runtime/` file.
- Mention `/squad` where `/squads` is described (README or skill text, whichever lists mod commands).

## AC

- AC1: with `SQUAD_DIR` set to `.../squads/plugin`, `/squad` opens the pane titled `Squad: plugin` whose data run is `squad-tree --json --squad plugin`; only that squad's rows show.
- AC2: `/squads` still runs `squad-tree --json` with no `--squad` and shows every squad (existing tests unchanged).
- AC3: no `SQUAD_DIR`: `/squad` opens nothing, shows the one-line notice, and starts no `squad-tree` process.
- AC4: reopening `/squads` after `/squad` shows every squad (the field resets).
- AC5: version bump: `grep -rn '0.11.9' .` over tracked files outside `.claude/squads/`, `.scratch/`, `docs/adr/` and the old blocks of `skills/squad-process-update/changelog.md` has no hit, and `.claude-plugin/plugin.json` says `0.11.10`; the version tests (`grep -rl '0.11' tests/` hits) pass.
- AC6: `claude plugin test` (via `tests/test_po_inbox_mod.py`) passes with the new command registered; `/squad` appears in the command list text where `/squads` does.

Technical:
- T0 (TL): tests run as `python3 tests/<file>.py` (no pytest here).
- T1: touched test files and the hits of `grep -rl '<touched path or changed string>' tests/` pass. Run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py` and `tests/test_instructions.py` (SQ-10) and quote the result in `## Behaviour`. No test newly skipped. No full suite: it is asked later through the Manager.
- T2: no QA is on the team: `evidence.md` has `## Behaviour` (a real run of the changed command, output quoted) and `## Review` (your own check of each AC and of the diff). The HANDIN evidence check must exit 0.
- T3: write tests only for these AC; extend an existing test file before adding a new one.

- T4 (TL, SQ-27): read this ticket and its `Files:` (at most 4 more files) before your first Edit or Write; no Edit, Write or STATUS by turn 15: send `STATUS <task>: still reading <what>, <n> more turns` to the Team Lead. Run `squad-usage` with each commit; end HANDIN with `ctx <n>k`.
- T5 (TL, SQ-26): HANDIN quotes `git merge-base --is-ancestor <previous passed sha> HEAD` (stacked branch).

## Comments
