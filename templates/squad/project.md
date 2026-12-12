# Project source map

**Where each kind of truth lives in this project. Roles read this instead of guessing paths.** Filled in by `/squad:squad-init`; the Manager keeps it current.

| What | Where |
|---|---|
| Project instructions | <the instructions file(s) every teammate follows, e.g. CLAUDE.md / AGENTS.md; team-level rules go here, through a PO-merged task> |
| Requirements | <spec / ticket / export paths> |
| Business AC | <where business AC live> |
| Technical AC / done rules | <conventions, definition of done> |
| Decisions | <decisions file / ADR folder> |
| Open questions for outside people | <open-points file; who answers it> |
| Tasks / tickets | `$SCOPE_DIR/tasks/` (the squad's own, the only copy). A project tracker, e.g. <Jira project>, is a mirror the squad updates when this row says so; never the source |
| Evidence | next to the ticket: `$SCOPE_DIR/tasks/<id>/evidence.md`, not on the Developer's branch (reviewers' working files and receipts: $SCOPE_DIR/evidence/) |
| Code repos | <repo paths; Developers get a worktree of these> |
| Test and lint commands | <per repo> |
| UI conventions / design system | <style guide, component folder, palette file; or none> |
| Running app | <how QA blackbox reaches it: URL, dev server, login> |

## Outside decision makers
- <name / role>: <what only they decide>. Questions go to <file>, never to them directly.
