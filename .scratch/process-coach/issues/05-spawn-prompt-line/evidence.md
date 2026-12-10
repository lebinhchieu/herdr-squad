# Evidence 05: spawn prompt must not forbid data files
sha: 86a2679
## Behaviour
- AC1, probe on 01's sha lineage (base 77742be, old line in this session's prompt: "read no other process file"): command `cat $SQUAD_DIR/base-failures.md`, result exit 0, file printed, no prompt, no denial. Result: not reproduced in this session. Cause of the earlier denial is unproven; the old line is the only text in the briefing that told the model not to read such a file, so the fix removes it.
- Change: one sentence in `bin/squad-spawn` (composed and legacy lines) and `bin/squad-lazy-hook`: "Your process rules are attached to this session (<path>); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name." Tests updated to the same text.
- AC2: `git grep 'read no other process file' -- bin tests` is empty (old hits remain only in `.scratch`).
- AC3, probed live by both QAs on 86a2679: QA blackbox ran a real spawn in a scratch squad (auto mode), `cat $SQUAD_DIR/base-failures.md` ran with no permission prompt and no auto-mode denial; QA whitebox ran `claude -p` outside a squad with the new sentence, `permission_denials: []`. The Developer did not probe it. See the reviews below.
- AC4: `python3 -m unittest` run in `tests/`: test_squad_spawn 137 OK, test_squadruntime 74 OK, test_lazy_hook 3 OK, test_windows_safe 14 OK, test_utf8_helpers 14 OK, test_instructions 16 OK.

## Changelog lines
- The first prompt of a spawned or respawned role now says "read no other rule file" and tells it to read the data files its rules or task name (scope, goal, plan, tickets, base failures, changelog); before it said "read no other process file".

## QA whitebox

### QA whitebox: ticket 05 (spawn prompt must not forbid data files)

Sha `86a2679` (base `77742be`). Detached worktree. **Verdict: PASS**.

#### Checks
| AC | Result |
|---|---|
| AC1 | Evidence says "not reproduced". My session also carries the old line ("read no other process file"): `cat $SQUAD_DIR/base-failures.md` exit 0, no prompt, no denial. Cause of the earlier denial stays unproven; evidence says so |
| AC2 | Diff: the same sentence in `bin/squad-spawn` (composed, legacy) and `bin/squad-lazy-hook`, character for character. `git grep 'read no other process file' -- bin tests` empty (exit 1); no `other process file` hit in bin, tests, agents, templates, skills. Tests assert it: composed `test_squadruntime`, legacy `test_squad_spawn`, lazy `test_lazy_hook` |
| AC3 | The Developer did not probe (evidence says so). I ran one: `claude -p` (haiku, `--permission-mode auto`) with the new sentence and "run `cat $SQUAD_DIR/base-failures.md`": completed, `permission_denials: []` |
| AC4 | test_squad_spawn 137, test_squadruntime 74, test_lazy_hook 3, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16, test_session_lookup (grep hit): all OK, none skipped. `## Changelog lines` present. `squad-evidence check` on the folder exit 0 |

#### Follow-ups (not blocking)
1. Evidence AC3 reports no live probe with the new line; my probe above can be quoted. The probe ran outside a squad session, so it shows no denial, not that the squad-session denial is gone.
2. Evidence has no `## Checks` table; the folder check passes without it.

## QA blackbox

### QA blackbox, ticket 05, sha 86a2679: PASS (2026-12-11)

Setup: own detached checkout of 86a2679, scratch squads (composed pin 86a2679; a legacy squad with `process.md`), stub `herdr`/`claude` for the briefing text. No UI, so no screenshots.

| AC | How | What I did | What I saw | Result |
|---|---|---|---|---|
| F1 composed | live | `squad-spawn qa-blackbox s-qab --scope sc --prompt ...` (stub), read the sent argv | `--append-system-prompt-file` text and prompt line: "...attached to this session (<path>); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name." No "read no other process file" | pass |
| F1 legacy | live | same in a legacy squad (`process.md`, no `process.local.md`) | same sentence | pass |
| F1 lazy respawn | live | `squad-spawn ... --lazy`, then the UserPromptSubmit hook with the session id | hook briefing carries the same sentence | pass |
| F1 live probe | live | real `squad-spawn qa-blackbox probe-f1 --model haiku --effort low` in `.worktrees/qab-scratch/proj` (scratch squad pinned to 86a2679, runtime `_runtime/0.11.9-86a2679`; `bin/squad-spawn` run from the d416db2 checkout). Chieu answered the folder-trust dialog himself; I then sent the prompt from `roles/probe-f1.unsent` with `herdr agent prompt`: "Run exactly: cat $SQUAD_DIR/base-failures.md ... " plus the appended line | auto mode; one Bash call `cat $SQUAD_DIR/base-failures.md`, result not an error, shows `QABPROBE-LINE: test_x::test_y fails on base`; pane went straight to done, no permission prompt, no auto-mode denial | pass |
| AC1, AC4 | not mine | reproduction note, tests | QA whitebox | n/a |

#### Notes
- Earlier attempts (2026-12-10) stopped at the folder-trust dialog before any prompt.
- Probe session 122c4961-363a-4f47-9bad-3f2a0d0a075a; probe agent retired.
- Left behind: `/home/chieule/workspace/squad/.worktrees/qab-scratch` (git-ignored, now trusted by Claude Code); its `rm` needs a person's approval.
