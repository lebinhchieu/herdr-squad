# 26 A lean start keeps the user's CLAUDE.md

Status: ready-for-human
Blocked by: none
Aim: Squad sessions follow the user's own CLAUDE.md
Seen in: a product goal outside this repo, 2026-12-28: the Manager wrote plain replies, because the reply-style rule lives in the user's CLAUDE.md. Asked for by Chieu.

## Problem
A lean start passes `--setting-sources project,local`, which drops the user's CLAUDE.md. `settings/lean.json` brings back skills, plugins and MCP servers, but had no way to bring back that file.

## Change
- `squad-spawn` copies `<config dir>/CLAUDE.md` into `roles/<agent>.skills/` (already given by `--add-dir`) and sets `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`.
- `lean.json` key `claude_md`: `true` by default, also with no file; `false` leaves it out; not a boolean refuses the start.

## Known limits
- The copy is made at spawn: an edit reaches a running agent at its next respawn.
- A relative `@import` in the user's CLAUDE.md does not resolve from the copy.
