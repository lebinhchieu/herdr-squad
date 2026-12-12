# 0044: The ticket is the squad's task file

Status: accepted (Chieu, 2026-12-12). Supersedes the ticket-source parts of 0020 (the `tickets:` line, `.scratch/<scope>/issues`, merging copies from Developer branches) and 0015 ("evidence next to the ticket" in the project, the evidence sha, `squad-evidence check --base` as a gate). It changes 0034: the HANDIN gate checks the scope's evidence folder, not a worktree.

## Context
In lastvil, scope combatfix had the same ticket twice: `.scratch/combatfix/sq51.md` and `tasks/sq51.md`. They drifted, and a Developer spent an `ASK` on which was newer. The plugin asked for both: roles drafted tickets in `$SCOPE_DIR/tasks/` (FILE-11, the path guard), and the first Developer task committed them to the project's ticket path. The board then merged the copies by number.

## Decision
- The ticket is `$SCOPE_DIR/tasks/NN.md` (or `NN-<slug>.md`), one copy, for every project. The plugin reads no ticket from the project and writes none there. `.scratch` and `tickets:` are gone from rules, templates and code.
- A project tracker such as Jira is a mirror. The project's `project.md` and overlay rules say when the squad updates it; the plugin names no tracker.
- Evidence is `$SCOPE_DIR/tasks/<id>/evidence.md`, the ticket path minus `.md`. It is not on the Developer's branch. The Developer ends with `STATUS <task>: evidence ready` and the receiver runs `squad-evidence check <folder>`. There is no evidence sha and no evidence-only commit.
- The HANDIN gate runs `squad-evidence check` on that folder. It needs no worktree and no sha. It still lets a hand-in go when the check cannot run (no ticket file, tooling error).
- `squadtask.slug_of` is the scope folder name (before: the `tickets:` slug), so the task events of a scope sit in `task-events/<scope>.jsonl`.
- Specs and ADR text are still committed by the first Developer task, to the path `project.md` names (FILE-11).

## Consequences
- The evidence check is no longer tied to a sha. A reviewer who wants the sha reads the verdict messages.
- Whether the evidence is in git depends on the squad folder: the `squad-init` mode "commit the durable files" tracks `tasks/`; "ignore everything" does not. The PO accepted this.
- `squad-evidence check --base` and `squadmergecheck.evidence_only` stay in the code for old scopes; no rule calls them.
- A squad that kept tickets in `.scratch` must move them: tickets into each scope's `tasks/`, drop the `tickets:` line, rename its `task-events/<slug>.jsonl` to the scope name, fix the `project.md` rows. The changelog lists the steps.
- Plugin 0.12.3; changelog v46.
