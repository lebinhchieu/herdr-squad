# 01 Build and copy a role's process skills

Status: ready-for-agent
Spec: `$GOAL_DIR/shared/contracts/skills.md` §2-§6; `$SCOPE_DIR/architecture.md`
Blocked by: none
Aim: A role's process skill set is built and copied
Estimate: 3h
Depends on: none
Files: `bin/squadskills.py` (new), `bin/squadrules_cli.py`, `bin/squad-process`, `bin/squad-watchdog` (one line), `templates/squad/skills/README.md` (new), `tests/test_squadskills.py` (new), `docs/adr/`

## Problem

Nothing reads a process skill folder, so no skill can reach a role. This ticket adds the one seam `squad-spawn` will call.

```diagram
plugin set + <squad>/skills/
▼
effective set (refuse here)
▼
targeting: role, squad-when
▼
copy into --out, print list
```

## Change

- New `bin/squadskills.py`: flat frontmatter reader (no YAML library), skill hash (§3), `classify` (per name: plugin, add, override, stale, clash, orphan, without raising; ticket 07 reuses it), effective set (raises on stale, clash, orphan, bad frontmatter), targeting, copy.
- Reuse: `squadcompose.read_home` and `ComposeError`, `squadrules.ROLES`, `matches`, `check_when_combination`, `normalize`.
- Bad frontmatter: no `SKILL.md`, no `---` block, no `squad-roles`, unknown role, unreadable `squad-when`.
- A stale, clash or orphan refusal names the skill and `squad-process upgrade --check`; stale also names both hashes. A bad frontmatter refusal names the skill and the reason.
- `bin/squadrules_cli.py`: subcommand `skills` with the arguments, output and exit codes of §6; list it in its docstring and in `bin/squad-process`.
- Older pin (§6.8) and legacy squad (§4) are handled in the seam: warn once only when `<squad>/skills/` holds a skill.
- New `templates/squad/skills/README.md` (the plugin set is empty in this scope).
- Base failure (`base-failures.md`): `bin/squad-watchdog` line 953 writes the stop marker with `write_text`. Write it with `open(..., 'w', encoding='utf-8', newline='\n')`; nothing else in that file changes.
- Commit with this ticket, from `$SCOPE_DIR/tasks/`: `docs/adr/0038-squad-process-skills.md`, the "Amended by 0038" lines in ADR 0016 and 0023, and the ticket files into `.scratch/squad-skills/issues/`.

Touched: `bin/squadskills.py` (new), `bin/squadrules_cli.py`, `bin/squad-process`, `bin/squad-watchdog` (one line), `templates/squad/skills/README.md` (new), `tests/test_squadskills.py` (new), `docs/adr/`.

## AC

- AC1: the seam copies exactly the delivered set into `--out/<name>/` and prints `<name>\t<plugin|squad>\t<bytes>` lines and `total\t<n>\t<bytes>`. `<bytes>` are the listing bytes of contract §10, not file sizes; the test asserts one fixture's known number.
- AC2: targeting: `squad-roles` list, `all`, `none`, and a `squad-when` that does not match.
- AC3: a squad add and an override with the current hash are delivered from the squad folder.
- AC4: stale, clash, orphan and bad frontmatter each exit 2 and write nothing, with the message of the Change bullet. One case per refusal, plus one `--dry-run` case and one case with a role the skill does not target; no matrix.
- AC5: no `templates/squad/skills/` in `--plugin-root`: nothing delivered, exit 0, one warning if the squad folder holds a skill.
- AC6: a squad without `process.local.md`: plugin set only, one warning if the folder holds a skill.
- AC7: `--dry-run` writes nothing.
- AC8: `python3 tests/test_windows_safe.py` passes (it fails on base c8ea7a8) and `python3 -m unittest discover -s tests -p test_squad_watchdog.py` still passes (121 on base; the file has no `main`, so running it directly runs nothing).
- AC9: the skill hash (§3) equals the recipe computed in the test; a CRLF copy and an added `__pycache__` file do not change it; editing the `squad-roles` line does.
- AC10: `docs/adr/0038-squad-process-skills.md` matches the scope draft, ADR 0016 and 0023 carry "Amended by 0038", and the 8 tickets are in `.scratch/squad-skills/issues/`.
- AC11: a skill folder of the effective set holding an entry that cannot be read (a dangling symlink) exits 2 and writes nothing, with and without `--dry-run`, naming the skill and the file. One test.

Technical:
- T1: conforms to `architecture.md`; C2 (symlinks resolved, Windows paths), C3 (no new dependency).
- T2: one test per refusal row and one for targeting (§11); touched tests and `grep -rl 'squadrules_cli\|squad-process\|squad-watchdog' tests/` and `grep -rl 'templates/squad' tests/` hits pass.
- T3: `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` pass and are quoted in `## Behaviour`. No test newly skipped.

## Start (SQ-27)

Read this ticket and its `Files:` (at most 4 more files) before the first Edit or Write. No Edit, Write or `STATUS` by your 15th turn: send the Team Lead `STATUS <task>: still reading <what>, <n> more turns`.

## Comments
