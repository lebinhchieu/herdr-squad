# 03 A lazily woken role misses messages sent while it was down

Status: ready-for-agent
Blocked by: 22, 24
Aim: Show missed messages after a lazy restart
Estimate: 1h
Depends on: 22, 24

Source: upstream-proposals retro (iterations/1.md, 1.summary.md Friction), 2026-11-24.

## Problem
A lazily respawned Tech Lead did not know about a HANDIN logged seconds before its notes were written (evidence/lazy-check/qa-b.md).

```text
hook text today      hook text after
read your notes      read your notes
                     + messages to you since
                       just before them
```

## Change
- `bin/squad-lazy-hook` adds to its instruction the `messages.jsonl` records whose `to` is the agent's name (a trailing ` [ref]` ignored) and whose `ts` is later than the notes' mtime minus 300 s.
- Read `<home>/messages.jsonl`; for a scope of a goal also the goal's.
- At most the 10 newest, oldest first, one line each: `ts`, `from`, first 200 characters of `text`.
- Any read error: the instruction as today.

## AC
- AC1: a record to the agent after its notes' mtime is listed with `ts`, `from` and text.
- AC2: a record 60 s before the notes' mtime is listed too.
- AC3: records to other agents, or older than 300 s before the notes, are not listed.
- AC4: no `messages.jsonl`, a line that is not JSON, or no notes file: the instruction is printed and nothing fails.
- AC5: version is 0.12.1: `git grep -nF '0.12.0' -- .claude-plugin/plugin.json` prints nothing, and the changelog has an entry for this scope's changes in the file's own format.
- AC6: the passed shas of 22 and 24 are ancestors of HEAD (HANDIN quotes `git merge-base --is-ancestor` for both); `tests/test_squad_usage.py` and `tests/test_squad_watchdog.py` pass on the merge.

## Behaviour
- B1: run the hook on a temp home with a lazy marker and a `messages.jsonl`: quote its `additionalContext`.

Files: `bin/squad-lazy-hook`, `tests/test_lazy_hook.py`, `.claude-plugin/plugin.json`, `skills/squad-process-update/changelog.md`.
SQ-10: also run `tests/test_windows_safe.py`, `tests/test_utf8_helpers.py`, `tests/test_instructions.py` and quote the result.

## Comments
