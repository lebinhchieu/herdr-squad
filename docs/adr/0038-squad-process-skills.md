# 0038: Process skills are pinned with the plugin, chosen per role at spawn, with a squad add/override folder

Status: accepted (Chieu chose D1, N1 and F1 as recommended, 2026-12-10; recorded in goal shared/decisions.md)

Amends 0016 (the process is now rules plus process skills; the overlay pattern and lint cover both). Amends 0023 (a rule that passes the move test can move to a process skill, not only to a phase tool).

Target path: `docs/adr/0038-squad-process-skills.md`, committed by the scope's first Developer task (FILE-11). The same task adds an "Amended by 0038" line to 0016 and 0023.

## Context
- A role gets its rules attached at spawn (0016). Many rules matter only at one moment, but they cost context bytes on every request. 0023 moved eight Manager rules to the tool that starts their phase. Most event-time rules have no such tool.
- Claude Code skills fit this: only the name and the description sit in context, and the body loads when the role invokes the skill.
- A spawned role already gets a per-agent skills folder, `roles/<agent>.skills/.claude/skills/`, passed with `--add-dir`. Today it holds only user skills named in `settings/lean.json`. It is not pinned, not per role, and absent when `SQUAD_SPAWN_USER_CONFIG=1`.
- The plugin's own `skills/` folder loads for every role and for Chieu's own session, as `squad:<name>`. It cannot be targeted per role.

## Decision
- **Process skill.** A skill that carries process text for squad roles. The plugin ships them in `templates/squad/skills/<name>/SKILL.md`. Claude Code never loads that folder by itself.
- **Owner (D1).** Plugin process skills are pinned with the plugin: they come from the pinned runtime, like the rules. A squad may add or override skills in `<squad>/skills/<name>/`. An override carries the hash of the plugin skill it replaces, like an overlay operation.
- **Targeting.** Flat `squad-*` keys in the SKILL.md frontmatter: `squad-roles:` and `squad-when:` use the rule grammar (0016). A squad copy adds `squad-base:`, `squad-why:` and `squad-upstream:`.
- **Names.** Every process skill name starts with `sq-` (N1).
- **Delivery.** At spawn, `squad-process skills` picks the skills for the role and the scope and copies them into `roles/<agent>.skills/.claude/skills/`. `squad-spawn` passes that folder with `--add-dir` on the lean path, and on the `SQUAD_SPAWN_USER_CONFIG=1` path when it holds a skill. Respawn and lazy respawn go through `squad-spawn`, so they get the same skills.
- **Rule to skill.** A rule that points at a skill has a `skill: sq-<name>` header line, and its body names the skill in backticks. That one-line trigger stays attached. Lint checks that the skill reaches every role the rule reaches.
- **Move test (amends 0023).** A rule may move into a process skill when a role needs it only at a known moment, it is not an authority gate, and it is not the rule that names the tool. Any acting role qualifies, not only the Manager. The trigger line stays attached, and the rule ID still resolves with `squad-process rule`. 0023's phase tools stay as they are.
- **Rules stay attached (2026-12-10).** On top of the move test, no process rule moves into a skill unless it clears all five checks: it saves at least 500 B net by a real compose; its moment is late or rare; no tool already prints it then; a miss is caught before merge; and each rule in it passes the 0023 move test. A pilot move gave no gain (net +50 B per carrying role), so none moved. Where a tool or hook already fires at the moment, it prints the rule instead (0023). The skill mechanism stays for squad-added skills.
- **Lint.** `squad-process lint` checks the process skills too. The full list is in the contract `shared/contracts/skills.md`.

## Why
- D1: the same reasons as 0016. A squad copy drifts (0005 lost rules). A plugin-only set rules out same-day fixes. Hash-pinned overrides make an upgrade list exactly what changed under a squad's edit.
- `templates/squad/skills/` and not `skills/`: the plugin folder loads for every role and for Chieu, so it gives no targeting and costs every session.
- `--add-dir` copy: the mechanism exists and works today (the lean skills). Agent frontmatter `skills:` preloads the full body, which defeats the purpose.

## Consequences
- A skill name is never reused or renamed in place. A removed plugin skill is listed in the process changelog. A squad override of a removed skill is listed by `squad-process upgrade --check`.
- A stale, clash or orphan squad skill, or one with bad frontmatter or unreadable files, refuses spawn and respawn (exit 2) before any worktree, label or herdr call, as a stale overlay operation does; respawn refuses after `herdr agent get` and renames the live agent back. The way out is `squad-process upgrade --check`, then `--apply --resolve sq-<name>=<keep|take>`, written only after Chieu's yes.
- A scope pinned to a plugin older than this ADR gets no process skills, its squad folder included: the pinned runtime has no `templates/squad/skills/`, so the seam delivers nothing and warns when `<squad>/skills/` has skills.
- The rules-to-skills metric counts both sides, per role: composed rule bytes saved minus skill listing bytes added. The Developer cap (0025) still counts rule bytes only.
- The skill listing has a budget. Over budget, Claude Code drops the descriptions of the least-used skills but keeps every name. A new skill is least-used, so the attached trigger line must name the skill.

## Alternatives rejected
- D1 (a) plugin-pinned only: no same-day fix in a running squad (rejected for rules in 0016).
- D1 (b) squad-owned copy seeded at `squad-init`: drifts from the plugin (0005).
- D1 (d) user-level skills (`~/.claude/skills` through `lean.json`): not pinned, not per squad, not per role.
- Plugin `skills/` folder: loads for every role and for Chieu, no targeting.
- `skills:` in the role card: preloads full bodies; the card loads live, not from the pin (0016).
- N1 no prefix: with a user's or project's skill of the same name, which copy loads under the bare name is unknown (ticket 07: no live probe could run, a throwaway config dir has no login; `squad-spawn` warns and claims nothing). `squad-` prefix: reads like a `bin/` tool (`squad-close`).
- F1 nested `metadata:` block: needs a YAML parser the repo does not have. A sidecar index file: an override then edits two files.
