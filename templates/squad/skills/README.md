# Plugin process skills

One folder per skill: `sq-<name>/SKILL.md`. `squad-process skills <role>` copies the ones a role gets into its
`roles/<agent>.skills/` folder. The set is pinned with the plugin; Claude Code does not load this folder by itself.

Frontmatter, flat one-line keys:
- `description:` required; with `when_to_use:` at most 300 bytes.
- `squad-roles:` required: role names (comma list), `all` or `none`.
- `squad-when:` optional, the rule `when:` grammar.

A squad adds or overrides a skill in `<squad>/skills/`. Its copy carries `squad-why:` and `squad-upstream:`
(`proposed`, `local-only` or `rejected`), and an override carries `squad-base:`, the hash of the plugin skill
it replaces. A stale, clashing or orphaned copy refuses the spawn: run `squad-process upgrade --check`.
