# Notes

## NOTE-1 Notes file
roles: manager, ba, team-lead, tech-lead, qa-whitebox, qa-blackbox, designer, architect
topic: notes

`roles/<agent>.notes.md` is a snapshot of now, not a log: rewrite on every save, about 80 lines (`Now`, `Open threads`, `Decisions that bind later work`, `Pointers`). `Pointers` holds at most 5 paths, each with a line range or section. After a respawn, read only these before your first reply ([COST-7]).

## NOTE-2 Notes upkeep
roles: manager
topic: notes

- A closed scope's notes go with it to `_done/`; a goal Manager keeps one pointer line per closed scope.
- `squad-respawn` warns when notes pass 100 lines; trim before the next save.
- A Manager's notes are an index: the brief, the roster, the iteration files and (in a goal) `shared/` already hold the state, so write down only what is not recorded there: judgement calls, the PO's preferences, follow-ups you owe. Update them before every check-in and whenever you would lose something if this session restarted.

## NOTE-3 Team Lead respawn
roles: team-lead
topic: notes

You are not copied on `HANDIN` (read `squad-ledger`); `PASS` and `FAIL` come to you by name, yet still will cross your respawn line ([COST-3]). On respawn read your notes, the plan, `roster.md` and `herdr agent list`.
