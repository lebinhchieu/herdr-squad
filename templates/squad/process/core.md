# Core

## CORE-1 Task states
roles: all
topic: lifecycle

`ready → building → (blocked ↔ building) → handed in → checking → passed | returned → building`.

## CORE-2 Message types
roles: all
topic: messages

`SendMessage` to `roster.md` names, in `ListAgents` or not: `<TYPE> <TASK-ID>: <text>`. Types: `ASK`, `ANSWER`, `DECISION`, `BLOCKED`, `HANDIN`, `PASS`, `FAIL`, `STATUS`.

## CORE-3 Owners
roles: all
topic: owners

Owners: Manager process, roster, team; Designer UI; the rest: [WHO-1e], [WHO-1d], [WHO-3b], [WHO-5].

## CORE-4 Two rounds
roles: all
topic: messages

No agreement after 2 exchanges: its owner decides; the Manager when the owner is one of you.

## CORE-5 Files first
roles: all
topic: files

Write durable things to a file, then send a pointer.

## CORE-6 Rules not attached
roles: all
topic: rules

A rule cited as `[ID]` but not in this file: `squad-process rule <ID>`. `squad-process who <ID>`: the roles it binds.
