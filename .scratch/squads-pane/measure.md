# Where /squads spends its time

Measured 2026-12-10 on this machine (WSL2, 16 cores, load under 1 when idle). Spec: `spec.md`; ticket: `issues/01-measure.md`.
No production file changed. The only new file besides this one is the bench helper `tests/bench_squad_tree.py` (59 lines, not a test).

Repos: `squad` is the main checkout `/home/chieule/workspace/squad` (3 squads, 188 KB of JSON, live: other agents write it while I measure).
`wpw` is `/home/chieule/workspace/wpw` (3 squads, 77 scopes, 420 KB). Both read-only; nothing was written there.

## Method

- **Cold.** `drop_caches` needs root, so cold = `posix_fadvise(DONTNEED)` on every file under `<repo>/.claude/squads`, `<repo>/.git` and this plugin's `bin/` right before the run (25 312 files for `squad`, 40 910 for `wpw`; `python3 tests/bench_squad_tree.py <repo> cold`). It drops the clean page cache of those files; the Python binary, libraries and the git binary stay warm. A real "untouched for a minute" start is the same or a little colder.
- **Warm.** The run right after the cold ones, nothing evicted.
- **Busy.** 16 `python3 -c "while True: pass"` loops (one per core, started and killed by PID), then 3 runs.
- 3 runs each; the tables give min and median in seconds (ms for the host side). Raw runs are in the cells.
- squad-tree stages run `python3 bin/squad-tree --json --repo <repo>` as a subprocess (what the pane runs); counts and cProfile run `squadtree.build` in-process with `subprocess.run` patched (`count`, `prof` modes of the helper).
- Host side runs in the plugin test kit (`claude plugin test`), alone in a scratch copy of the plugin (the full run starts 12 test files at once and its numbers are 2 to 3 times worse). The tree JSON came from `squad-tree`, embedded as a string, served by the kit's `process.run` stub. The kit's clock is not the engine's: what is not measured is the engine's real spawn of `process.run` and the terminal paint.

## 1 `squad-tree --json` (cold start of the process included)

| Repo | State | Runs wall s (user s) | min | median |
|---|---|---|---|---|
| squad | cold | 0.356 (0.145), 0.363 (0.162), 0.437 (0.192) | 0.356 | 0.363 |
| squad | warm | 0.224, 0.256, 0.292 (0.18 to 0.21) | 0.224 | 0.256 |
| squad | warm, idle machine (an earlier batch) | 0.173, 0.177, 0.183 (0.135) | 0.173 | 0.177 |
| squad | busy | 0.499, 0.599, 0.836 (0.22 to 0.31) | 0.499 | 0.599 |
| wpw | cold | 0.954 (0.52), 1.024 (0.51), 1.113 (0.52) | 0.954 | 1.024 |
| wpw | warm | 0.502, 0.545, 0.577 (0.42 to 0.48) | 0.502 | 0.545 |
| wpw | warm, idle machine (an earlier batch) | 0.482, 0.488, 0.509 (0.39 to 0.42) | 0.482 | 0.488 |
| wpw | busy | 1.536, 1.939, 2.406 (0.68 to 0.91) | 1.536 | 1.939 |

JSON bytes: 188 254 (`squad`), 420 237 (`wpw`). The `squad` numbers drift between batches because its tree changes while agents work.

Subprocess calls (in-process build, `count` mode), warm; 3 runs for `wpw` (git 0.216, 0.231, 0.255 s; build 0.39, 0.43, 0.43 s; 120 calls each), 2 for `squad` (git 0.054, 0.058 s; 27 calls):

| Repo | git calls | git time s | herdr calls | herdr time s | build s |
|---|---|---|---|---|---|
| squad | 27 | 0.054 | 1 | 0.004 | 0.078 |
| wpw | 120 (`ls-tree` 60 = 0.107 s, `merge-base` 51 = 0.106 s, `for-each-ref` 9 = 0.027 s) | 0.216 to 0.255 | 1 | 0.004 | 0.39 to 0.43 |

Fixed cost of every run, whatever the repo: bare `python3` 10 ms; `import squadio, squadtree` adds about 90 ms, because `squad-tree` sets `sys.dont_write_bytecode` and `bin/__pycache__` does not exist, so every run compiles every module (with a warm pyc cache the same import takes 65 ms instead of 120 ms: about 55 ms per run). `squad` with no work to do (this worktree, no squads): 0.091 s.

## 2 Python phases of `squadtree.build` (cProfile, `wpw`, 0.60 s under the profiler; the top 10 by cumulative time, with the generic `lstat` and `poll` lines left out, leave these 8)

| calls | cumulative s | function |
|---|---|---|
| 1 | 0.603 | `squadtree.build` |
| 3 | 0.602 | `squadtree._squad` (in-process, per squad: guardian about 0.43 s of work, ecapture 0.05 s, mcid 0.02 s, first build; 0.18 s once memoised) |
| 72 | 0.550 | `squadboard_list.scope_row` |
| 72 | 0.406 | `squadboard_list._tickets` / `squadtickets.scope_tasks` / `_scope_tasks` |
| 121 | 0.234 | `subprocess.run` (120 git + 1 herdr) |
| 120 | 0.231 | `squadboard_git._git` |
| 98 | 0.225 | `squadtickets._folder_rows` |
| 36 | 0.219 | `squadtickets._branch_copies` |

By own time the top is `select.poll` 0.167 s (waiting for git), `fork_exec` 0.025 s, then regexes and path handling at 0.01 s each. In `squad` the same list ends at 0.101 s with 0.058 s in `_git`.

Reading it: of the 0.5 s warm wall in `wpw`, about 0.1 s is interpreter and compile, about 0.22 to 0.25 s is waiting for git, about 0.15 s is Python reading files and building rows. In-process the second `build` takes 0.2 s and runs 9 git calls instead of 120 (`squadtickets` memoises by sha), but a one-shot process never gets that.
Cold adds about 0.5 s on `wpw`; most of it is reading git objects and the `.claude/squads` files from disk (the Python side is the same 0.42 to 0.52 s of user time).
`--squad guardian` alone takes 0.53 to 0.55 s, `--squad ecapture` 0.13 to 0.16 s, `--squad mcid` 0.12 s: one squad is the whole cost.

## 3 Host side (plugin test kit, scratch copy, `wpw`-size and `squad`-size tree, 100 columns, 30 body rows)

Each cell: median of the run's repeats; min and median across 3 runs of the kit (ms).

| Stage | squad runs | min | median | wpw runs | min | median |
|---|---|---|---|---|---|---|
| `parseTree` | 0.24, 0.21, 0.27 | 0.21 | 0.24 | 0.52, 0.53, 0.58 | 0.52 | 0.53 |
| `listRows` | 0.02, 0.02, 0.03 | 0.02 | 0.02 | 0.09, 0.11, 0.26 | 0.09 | 0.11 |
| `rowSegs` for all rows (16 / 84) | 30.2, 30.0, 34.1 | 30.0 | 30.2 | 197.7, 235.2, 209.8 | 197.7 | 209.8 |
| `fitCells` for all rows (16 / 84) | 26.9, 22.9, 27.3 | 22.9 | 26.9 | 127.8, 131.8, 135.6 | 127.8 | 131.8 |
| First draw (`ui.mount`, list, 30 rows window) | 50.0, 54.0, 53.4 | 50.0 | 53.4 | 117.4, 131.0, 129.3 | 117.4 | 129.3 |
| Redraw after a press (detail then back) | 54.4, 62.7, 58.7 | 54.4 | 58.7 | 166.3, 197.0, 242.2 | 166.3 | 197.0 |
| Redraw after a refresh (new tree in the atom) | 52.9, 60.5, 57.0 | 52.9 | 57.0 | 126.2, 206.6, 161.5 | 126.2 | 161.5 |

`parseTree` and `listRows` are free (under 1 ms for 420 KB). The cost is in drawing a row: `rowSegs` takes 2 to 3 ms a row and `fitCells` about 1.6 ms a call. Cause: `cellWidth` in `hooks/po-inbox/core.ts` calls `inRanges` for every character, and `inRanges` is `ranges.some(([a, b]) => ...)` over 53 ranges (6 zero-width, 47 wide) (destructuring a pair per range per character). A 60-character string costs 0.6 ms; a row calls it several times (`fitCells`, `clipSegs`, `padSeg`, `widths`). Every render (open, press, scroll, tick with new data) pays it for the visible window.

Probe, in the scratch copy only (not in the repo): `if (c < 0x300) { w += 1; continue }` as the first line in the loop of `cellWidth` (a character below U+0300 is neither zero-width nor wide). Same bench, 3 runs, median ms:

| Stage | squad before | squad after | wpw before | wpw after |
|---|---|---|---|---|
| First draw | 53.4 | 14.2, 13.7, 18.8 (14.2) | 129.3 | 15.7, 14.8, 14.9 (14.9) |
| Redraw after a press | 58.7 | 8.1, 8.1, 7.4 (8.1) | 197.0 | 17.2, 16.1, 17.0 (17.0) |
| Redraw after a refresh | 57.0 | 15.3, 16.2, 16.4 (16.2) | 161.5 | 25.6, 24.6, 28.0 (25.6) |
| `rowSegs` all rows | 30.2 | 1.2 | 209.8 | 5.4 |
| `fitCells` all rows | 26.9 | 0.1 | 131.8 | 0.3 |

## 4 The refresh path (`hooks/squads/actions.ts`), by a run in the kit with the stub held open

| Moment | What the user sees | Measured |
|---|---|---|
| First open in a session (no tree yet) | header and `Reading .claude/squads …` until the run ends; then the whole list at once | pending run: the 2 lines above; run ended: 30 lines. Wait = the run of section 1 (wpw: 0.5 s warm, 1.0 s cold, 1.5 to 2.4 s busy) + the first draw (130 ms) |
| Second open (the atom still has the last tree) | the last tree at once, in the same frame; the new tree replaces it when the run ends | pending run (held): the list with `guardian needs 4  22 open`; exactly 1 run started. So candidate (a) already exists for every open after the first |
| While open | one run every 10 s (`REFRESH_MS`), only while `isOpen` and no run pending; no marker that the tree is old | 3 runs in 30 s of kit clock |
| A run that fails | the last good tree stays, one error row above it (tested) | unchanged |

`session.start` already starts the mod (`hooks/register.tsx` calls `squads/actions.start`), but `start` only registers the command and the timer: no run happens before the first `/squads`.

## 5 Busy machine

Section 1 has it: `wpw` 1.5 / 1.9 / 2.4 s (min 1.54, median 1.94) against 0.50 / 0.55 / 0.58 warm: about 3.5 times. `squad` 0.50 / 0.60 / 0.84 against 0.22 / 0.26 / 0.29. User time rises too (0.68 to 0.91 s against 0.42 to 0.48 s): the CPU is shared, and the 120 git processes each queue for a core.

## Slowest stage, and what Chieu feels first

- **Slowest stage: the `squad-tree` process in a big repo.** `wpw`: 0.50 to 0.55 s warm, 0.95 to 1.11 s cold, 1.5 to 2.4 s busy. Inside it: about 0.22 to 0.25 s git (120 calls, 45 percent of the warm wall), about 0.15 s reading and building rows, about 0.1 s interpreter and compile. Parse (0.5 ms) and the JSON size (420 KB) are not a cost. Chieu's own `squad` repo: 0.18 to 0.26 s warm, 0.36 s cold, not visible by itself.
- **Felt first: the empty `Reading .claude/squads …` on the first `/squads` of a session**, for the 0.5 to 1.0 s of that run (up to 2.4 s busy), then a 130 ms freeze for the first draw in `wpw`. After that every later open in the same session is instant (the atom holds the tree). Not tested: whether an atom survives a new session (the source says it outlives a mod reload); if it does, the first open of a later session shows an old tree at once and (b) matters only for the first ever.
- **Felt on every later action: the host draw.** In `wpw` each press, back, scroll or 10 s refresh redraws in 130 to 240 ms (`cellWidth`); in `squad` 50 to 60 ms. That is the "slow to show" part: it repeats on every interaction, while the run happens once.

## Appendix: host bench recipe (scratch, not committed)

```
M=$TMPDIR/mod; cp -r hooks types .claude-plugin tsconfig.json $M/; rm $M/hooks/po-inbox/*.test.ts $M/hooks/squads/squads.test.tsx
python3 bin/squad-tree --json --repo /home/chieule/workspace/wpw   # -> hooks/squads/zz-wpw.ts as: export default String.raw`<json>`
# hooks/squads/zz-bench.test.tsx (imports ./core, ./actions FRESH_UI, ./testkit boot and pane, ./textdump):
#   parseTree(text); listRows(tree, ui); widths(rows); rowSegs(r, 100, tree.generated, nameW, nextW) per row; fitCells(...) per row
#   const w = await boot($, on, text); await $.command.run({command:'squads', args:''}); await w.clock.settle()
#   const m = await $.ui.mount(pane('terminal', 100, 30)); await m.drawn()            // first draw
#   await $.ui.press({plugin:'squad', key: rows[i].key, surface:'terminal'}); await m.drawn()   // redraw
#   w.gate = new Promise(...)  // hold process.run to see the pending screens of section 4
cd $M && claude plugin test .        # timing with performance.now(), 3 runs
```

## Fix plan for 02

Target of 02 AC1: first draw has data in under 300 ms warm, or the slowest stage drops by 40 percent in `wpw`. Candidates, with cost and gain in ms (`wpw`, warm unless said):

| Fix | Gain | Cost / risk | Verdict |
|---|---|---|---|
| (b) one background `squad-tree` at `session.start` | First open: 500 ms warm, 1000 ms cold, up to 2400 ms busy of `Reading …` gone, if the run ended before `/squads` (it starts at session start; a user types `/squads` seconds later at least). Data is old by the age of the session; the 10 s refresh replaces it | One run per session: 90 ms in a repo with no squads, 0.5 s CPU in `wpw`, off the user's path. No write. The mod cannot test `.claude/squads` first: a test forbids `$.fs` in `hooks/squads`; the run itself returns an empty tree | **Chosen** |
| Host `cellWidth` fast path for characters below U+0300 (not on the list (a) to (e); found here) | First draw 130 to 15 ms (-115), each press 197 to 17 ms (-180), each refresh redraw 162 to 26 ms (-136); `squad` 53 to 14 ms | One line in `hooks/po-inbox/core.ts`, shared with the inbox, so its tests run too (`hooks/po-inbox/*.test.ts`, `tests/test_po_inbox_mod.py`). Same results for every character | **Chosen**, Team Lead to confirm it is in scope (it is outside the (a) to (e) list) |
| (d) batch the git calls | `ls-tree` 60 calls 107 ms to about 1 call `git cat-file --batch` about 10 ms: -95 ms; `merge-base` 51 calls 106 ms: -100 ms only if batched too (no single git command; needs `rev-list` per branch against main, to check). Total -95 to -200 ms of 500 (19 to 40 percent) warm; more cold | Changes `squadtickets._branch_copies` and `squadboard_git`, which the board uses too: same numbers must come out (`tests/test_squadboard_git.py`, `tests/test_squadtree.py`, scratch squad diff of `squad-tree --json`). Largest code change | **Chosen second**, `ls-tree` part first; do the `merge-base` part only if it keeps the output equal |
| (a) draw the last tree at once and refresh behind it | None new: already so for every open after the first (section 4). The only addition would be the "refreshing, N min old" marker (0 ms) | Text change in the pane, `tests/test_instructions.py` | Not chosen (exists); with (b) the first open is covered too |
| (c) active squad first | `wpw`: 0 ms where it matters: `guardian` is about 0.43 s of the 0.5 s run (`--squad guardian` 0.53 s with the 0.1 s start, `ecapture` 0.15 s, `mcid` 0.12 s). Helps a small active squad only | Two runs per refresh, plus the active squad is unknown in a plain session (`/squads` is for the plain session); more total CPU | Not chosen |
| (e) smaller or lazier JSON | Under 1 ms: parse is 0.5 ms for 420 KB; the pipe is not measurable | Additive-only rule makes it hard to shrink | Not chosen |

Expected result of the chosen set, `wpw` warm: first draw already has data when `/squads` is typed (a pending run costs nothing to the user), the draw itself 130 to 15 ms, every press and refresh redraw 160 to 240 to 17 to 26 ms; the 10 s refresh still takes 0.5 s in the background, less by 95 to 200 ms with (d). That meets AC1 of 02 by the second alternative (data in the first draw, under 300 ms warm) without (d).

Asks Chieu (not chosen, not in the plan):
- Let `squad-tree` write `.pyc` files (drop `sys.dont_write_bytecode`, or set `PYTHONPYCACHEPREFIX` to a temp folder): -55 ms on every run (120 to 65 ms for the imports). It is a write by the tool, though not by the pane. ADR 0026 says the pane writes nothing; the tool writing `__pycache__` in the plugin folder is a different question.
- A tree cache file: not needed by this plan (the atom holds the tree in memory; (b) fills it).
