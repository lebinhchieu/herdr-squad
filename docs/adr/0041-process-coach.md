# Token Coach becomes Process Coach

Status: accepted (goal process-skills, 2026-12-10)

**Decision:** the role `token-coach` is renamed `process-coach` in plugin 0.12.0 (role-short `coach` and phase `coach` stay). The old name works through 0.12.x and is removed no earlier than 0.13.0.

- `squadrules` reads `token-coach` as `process-coach` in every `roles:`, `aware:`, `squad-roles` and role argument. Raw attribute lines, and so rule and skill hashes, are not rewritten.
- A spawn uses the name its plugin root knows: `process-coach` when `agents/process-coach.md` exists there, else `token-coach`. Detection is by file, not version (as contract skills.md 6.8).
- **Squad files keep `token-coach` through 0.12.x.** `process.local.md` and `<squad>/skills/` are not pinned: every open scope reads the live files with its own engine. An older engine ignores an overlay op for `process-coach` (compose exits 0, the Coach loses the rule), its lint fails, and an engine with skills refuses every spawn on `squad-roles: process-coach`.
- `settings/process-coach.local.json` wins; with it missing, `token-coach.local.json` is read, and the other way round.
- `squad-process upgrade --apply` copies the old settings file to the new name and keeps the old one: old engines read only it. It rewrites no overlay or skill line.
- Every Team Lead guard refuses both names.
- An overlay stopgap's `until: <ticket>` line is the last attribute line. An older engine prints it as body text; anywhere earlier its lint fails.
- Rules ITER-6 to ITER-10 are the Coach's rules; moving rules into skills (0038) does not move them.
- The goal ships as one plugin release, 0.12.0, in one changelog block (v43; v42 went to 0.11.10). Its scopes bumped no version; its last plugin ticket set version and date.

**Why:** squads and open scopes keep their own pin, but share one overlay and one skills folder.

**At removal (0.13.0 or later, not this goal):** `upgrade` rewrites overlay and skill role names and removes the old settings file; the alias and the fallback go. Only once no open scope is pinned below 0.12.0.
