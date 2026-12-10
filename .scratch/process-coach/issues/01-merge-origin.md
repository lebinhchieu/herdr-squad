# 01 Merge origin/main

Status: claimed

Aim: bring origin's 0.11.9 (`bee7bae`) into the process-coach scope and move this goal's changelog block to v41.

## AC (Chieu 2026-12-10, "(b)")
1. `git merge --no-ff bee7bae`; `bee7bae` and `bcf662f` are both ancestors of HEAD.
2. This goal's changelog block is headed `## v41 — unreleased`, above origin's `## v40 — 2026-12-06`; origin's v40 block is identical to `bee7bae`'s; this goal's block changes only in its heading; no conflict marker is left.
3. No other hand edit: the diff against the merge-tree result lists only the changelog and files under `.scratch/process-coach/`.
4. `.claude-plugin/plugin.json` version is `0.11.9`; no bump here.
5. The 14 listed test files and `squad-process lint` pass.
6. Evidence: `.scratch/process-coach/issues/01-merge-origin/evidence.md`.
