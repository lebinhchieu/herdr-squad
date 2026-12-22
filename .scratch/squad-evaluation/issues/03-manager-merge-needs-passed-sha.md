# 03 The Manager's `git merge` needs a passed sha

Status: done
Blocked by: none
Aim: a merge into main happens only for a sha `squad-merge-check` accepts
Estimate: 2h
Depends on: none

## Why
`templates/squad/settings/manager.json:8` puts `Bash(git merge:*)` in `allow`, while `push`, `rebase` and `reset --hard` sit in `ask` (:11). MRG-2 (`templates/squad/process/merge.md:32`) says to merge only a passed sha after Chieu says yes. Today only that prose stands between the Manager and a merge.

## Decision (proposed, Chieu may change)
A PreToolUse hook, not a move to `ask`. A move to `ask` adds a confirm prompt right after Chieu has already said yes in chat. A hook checks the thing that matters (the sha passed) and adds no click.

## Technical AC
- T1 For the Manager, a `git merge` Bash call whose current branch is `main` or `dev` runs `squad-merge-check <sha-or-branch>` first. On `VERDICT: refuse` the call is denied, and the reason quotes the refuse line.
- T2 A merge inside a worktree branch (SAFE-1: "`git merge` only inside it") is not checked.
- T3 `git merge --abort` is never blocked.
- T4 When `squad-merge-check` cannot run (no scope home, tool error), the hook denies and says why. This is the opposite of the HANDIN gate (ADR 0034), because a merge is hard to undo. The reason names the manual way: Chieu runs the merge himself.
- T5 Chieu's yes stays a rule (ITER-5, ADR 0035). The hook does not replace it.
- T6 Tests: a new case in an existing hook test file (`tests/test_hooks_json.py` for the registration; the hook's own cases next to `tests/test_squad_merge_check.py`). Run them, plus the `grep -rl 'git merge' tests/` hits (`test_templates.py`).

Files: `hooks/hooks.json`, a new `bin/squad-merge-gate` (or a mode of `squad-merge-check`), `templates/squad/settings/manager.json` only if the matcher needs it, tests above.

## Comments
- 2026-12-21: built on branch `squad-eval-fixes` (uncommitted): new `bin/squad-merge-gate`, registered after `squad-manager-guard` (timeout 90). Changed from T1: it checks every Manager `git merge` outside a linked worktree, not only on `main`/`dev`, since MRG-1 merges into whatever the project root has checked out. A goal Manager prefixes `SCOPE_DIR=<scope home>`. MRG-2 names the hook. A crash inside the hook itself still lets the command run (hooks never fail); a check that cannot run denies. Tests: test_squad_merge_check (MergeGate), test_hooks_json, test_windows_safe, test_session_lookup, test_team_lead_perms, test_squad_merge_record, test_squad_manager_guard, test_templates, test_squad_spawn: OK.
