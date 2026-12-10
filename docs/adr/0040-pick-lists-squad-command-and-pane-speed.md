# 0040: Numbered pick lists, `/squad` for a squad session only, and a faster `/squads` that still writes nothing

Status: accepted (Chieu, 2026-12-10, away: E1). Builds on 0026 (the squads pane lists every home, read-only) and 0039 (a manual resume starts the watchdog). Amends one consequence line of 0026 (see "0026 stands" below); contradicts no other accepted ADR.

## Context
Goal squads-ux (scopes start-resume and squads-pane) closed three gaps: `squad-start` made the user type a name it could list, `/squads` showed every squad although a squad session wants only its own, and `/squads` was slow to show data. 0039 holds the resume-watchdog decision; this ADR holds the rest.

## Decision
- **Pick lists.** `squad-start` prints a numbered list in the terminal and reads the choice in two cases: several squads exist and neither `--squad` nor `SQUAD_DIR` names one (a single squad is taken silently), and `--resume` without a name (squad first, then goal or lone scope). The list is a light read: kind, name, last touched and the one-line brief; open goals and lone scopes only. It never reads the `/squads` facts (git, herdr, inbox, process calls), because those are what make `/squads` slow. The code is `bin/squadpick.py`.
- **`squad-start --list`** prints the numbered squads or, with `--squad S` (or `SQUAD_DIR` set), the open goals and lone scopes of that squad, and exits. `--squad S` looks only in the nearest `.claude/squads` above the current directory that holds a squad (else the git root's), never another repo (0026); `SQUAD_DIR` wins over `--squad`. A scope inside a goal is never a pick row: a goal is picked, its scopes are not.
- **`/squad`** opens the same pane for the session's own squad only (`squad-tree --json --squad <name>`, name taken from `SQUAD_DIR`). In a plain session (`SQUAD_DIR` not set) it shows one notice, `/squad works in a squad session. /squads lists every squad.`, opens nothing and runs nothing. `/squads` is unchanged and still lists every squad.
- **`/squads` speed: measure first, then fix the slowest step** (`.scratch/squads-pane/measure.md`). Three fixes, none writes a file:
  - one background `squad-tree` run at `session.start`, so the first `/squads` finds a tree in memory (the `squadsTree` atom) instead of `Reading ...`;
  - an ASCII fast path in `cellWidth` (`hooks/po-inbox/core.ts`, shared with the inbox): a character below U+0300 is neither zero-width nor wide; same widths for every character;
  - one `git cat-file --batch` for the `ls-tree` calls of `squadtickets._branch_copies` (same rows out; one deadline for the two git calls).
  Measured on `wpw` (77 scopes, 420 KB), warm: `squad-tree --json` median 0.527 s to 0.384 s (-27 percent); first draw with data 157 to 186 ms before, 38 to 54 ms after (under the 300 ms target; holds when the start run has finished, 0.4 to 0.5 s warm in `wpw`).

## 0026 stands
0026 said the pane writes nothing and starts only `squad-tree`. Both hold: the start-up run is `squad-tree` for data, it writes no file (it sets two atoms, which are state, not files), and no cache file was built. One consequence line of 0026, "the mod loads in every session and does nothing until `/squads`", is refined: the mod now makes that one `squad-tree` run at session start, and nothing else.
- A cache file is not allowed without asking Chieu (0026's no-write rule). Two ideas were measured and left for Chieu, not decided: letting `squad-tree` write `.pyc` files (about 55 ms a run) and a tree cache file.

## Consequences
- Every session with the plugin starts one `squad-tree` run: about 90 ms in a repo with no squads, 0.5 s of CPU in `wpw`; N roles of a squad start N runs at once. The mod cannot test for `.claude/squads` (no `$.fs` in the mod).
- If the start run fails, the first `/squads` shows the error row at once (0026's failure rule: the last good tree is kept, the error shown).
- A reload can start a second run; both write equal data.
- A pick list is pure text and costs milliseconds (80 scopes in about 6 ms), so `squad-start` stays quick; the `/squads` view stays the place for facts.

**Alternatives rejected:** a tree cache file (0026: no write, and the atom holds the tree); running the active squad's tree first (no gain where the cost is: one big squad is the whole run); a smaller JSON (parse is 0.5 ms for 420 KB; additive-only rule); showing board facts in the pick list (it would bring back the 0.5 s).
