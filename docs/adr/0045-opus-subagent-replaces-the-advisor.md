# A hard task gets an Opus High subagent, not the advisor tool

Status: accepted (PO 2026-12-12)

Amends 0016 and 0017: where they say "after an advisor call", it is now the subagent below.

No squad role has the advisor tool: `advisorModel` is `""` in every settings template. A role spawns one subagent (`model: opus`, `effort: high`, no fork), briefed from files, and only for a task with 3 returns or one the Tech Lead (else the Manager) marks complex in its task file; an irreversible design choice counts (LC-25, LC-26).

Why: the advisor forwards the whole conversation on each call, and roles called it outside the points the PO set. A subagent reads only the files it is given, and its trigger is a written rule.

Cost: the subagent does not see the session, so the brief must name the files that hold the problem.

To go back: a squad sets `advisorModel` in `settings/<role>.local.json`; LC-25 still says when to get a second opinion.
