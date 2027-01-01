# claude-accounts

**Source of the two-account Claude launchers (`c`, `c1`, `c2`, `c3`, `cdefault`, `cswitch`, `cwake`, `cautoswitch`). `install.sh` links them into `~/.claude-accounts` and the skill into `~/.claude/skills/`.** Run it from the main checkout, never from a task worktree.

## Install

1. From the **main checkout**: `bash tools/claude-accounts/install.sh --dry-run`. It writes nothing and prints the full plan and the resolved source dir.
2. Read the diffs and every `refuse` or `unexpected:` line.
3. Run `bash tools/claude-accounts/install.sh --force`. The first install needs `--force` on a home whose `HANDOFF.md` or `SKILL.md` differs from the repo copy (they do after this iteration's doc edits); without it the item is refused and nothing changes. `--force` moves each replaced original to `~/.claude-accounts/.install-backup/` first.

The install deletes leftovers (`<managed name>.bak-*`, `.new`, `.orig` in `~/.claude-accounts` and `bin/`, and a `__pycache__` holding only `*.pyc`) and does not back them up, with or without `--force`; `--dry-run --force` lists each as `delete:`. (A differing skill folder moved by `--force` goes to `.install-backup/` whole, leftovers inside it included.)

**Deploy plan (the PO runs it; the squad never does):**

1. The PO asks the Manager to merge the integration branch into `main`.
2. In the main checkout: `bash tools/claude-accounts/install.sh --dry-run`. Read the plan: nothing marked `refuse` and no `unexpected:` line you care about.
3. `bash tools/claude-accounts/install.sh --force` (needed once: `HANDOFF.md` and `SKILL.md` differ from the repo copy). Safe while the statusline, popup or a running `cautoswitch` use the files (atomic swaps).
4. Check: see "Post-install check" below, and open a new shell for `command -v c1`.
5. Later, the PO's choice: retire `~/.claude-accounts/.git`.
6. **Rollback:** `bash tools/claude-accounts/install.sh --unlink` (real copies again), or restore from `~/.claude-accounts.rar` / the live `.git`. Never `git checkout` another branch in the main checkout while linked (see Hazards).

The install never edits `.bashrc` or the statusline. It touches the herdr config in one case only: when `config.toml` exists and has no `[ui.sidebar.spaces]` section, it appends one whose first row shows the `$account` token next to the space name, then runs `herdr server reload-config`. A config that already has that section is never edited (the install prints `manual:` if `$account` is missing). A missing config is skipped. It swaps links atomically, so the statusline, the popup and a running `cautoswitch` keep working while it runs.

| Flag | Does |
|---|---|
| `--dry-run` | Print the plan, change nothing. Exit 1 when a real run would refuse |
| `--force` | Replace a differing live file or skill folder, after moving it to `.install-backup/` |
| `--allow-worktree` | Run from a linked worktree (tests only; the worktree is deleted at squad close) |
| `--unlink` | Rollback: turn every link made here back into a regular copy; state untouched |

## Windows (Git Bash)

`install.sh` detects Git Bash and **copies** instead of linking (file symlinks need admin there), so rerun `bash tools/claude-accounts/install.sh --force` after a repo change. Accounts are `~/.claude`, `~/.claude-2`, `~/.claude-3`, as on WSL. `lib.sh` joins accounts 2 and 3 to account 1 with hardlinks (files) and junctions (folders), and re-joins a hardlink Claude split. Copy mode also installs `windows/claude-accounts.ps1` (pwsh) and the older group watcher `windows/autoswitch.py` with its `windows/usage.py`. `--copy` forces this mode on Linux (tests).

`cswitch`, `cautoswitch` and `cwake` run on Git Bash too. Git Bash has no `/proc`, so `bin/caproc.py` asks `herdr pane process-info` for the pane's `claude` (pid, argv, shell) and reads its environment (`SQUAD_NAME`, `CLAUDE_CONFIG_DIR`) from the process memory (same user only). `cswitch` restarts a bash pane with the launcher's full path (a non-login bash has no PATH entry for it) and a PowerShell pane with the bare function name. Wake markers are stored as `wake-pending/w1_p2` (a file name cannot hold a colon). Needs `python3` on PATH.

A new PowerShell shell clears an inherited `CLAUDE_CONFIG_DIR` when its default account is 1, so a pane opened by a herdr server that was started from c2 or c3 still runs on account 1. The profile never sets `CLAUDE_CONFIG_DIR` to `~/.claude`.

## Commands added by autoswitch

| Command | Does |
|---|---|
| `cwake <pane>` | Wake a pane that is idle with ONE short prompt (skips a pane without `SQUAD_NAME` or without a live claude); `cwake --mark <pane>` records pending work in `wake-pending/<pane>`. Normally called by `cswitch`/`cautoswitch` |

**Wake rule:** `cautoswitch` moves every off-default squad pane silently; only a pane with pending work (cut-off turn or `blocked`, failed send, unanswered message) is woken once after its workspace's batch, markers expire after 30 min, `CSWITCH_WAKE=off` restores move-only. Details, unverified items and the PO live-probe checklist: `HANDOFF.md`. After an install, restart `cautoswitch`.

**Squad agents respawn, not resume:** an agent with a roster row is asked to write its notes and run `squad-respawn` (`--lazy` when idle); it is `cswitch`ed only when it is not `working` on a full account or after `CSWITCH_NOTES_WAIT` s (default 600), or when the respawn lands off default again. `CSWITCH_RESPAWN=off` restores resume. Needs a `~/.bashrc` line that sets `CLAUDE_CONFIG_DIR` from `cdefault` (see `HANDOFF.md`; `install.sh` never edits it). Restart a running `cautoswitch` after the merge. The live ask and self-respawn are unverified until a real switch.

## Post-install check (PO)

- `ls -l ~/.claude-accounts ~/.claude-accounts/bin ~/.claude/skills/claude-accounts`: links point into this checkout.
- `cdefault` prints the default; `ACCT_NO_WS_DEFAULT=1 c1 --version` runs.
- `echo x | ~/.claude-accounts/usage-popup.sh` prints usage; in herdr, `prefix+u` opens the popup.
- A new shell: `command -v c1` finds `~/.claude-accounts/bin/c1`.
- After the next status-line refresh, `usage-1` or `usage-2` in `~/.claude-accounts` has a new mtime.

## What stays in `~/.claude-accounts`

State, never in the repo (`.gitignore` lists it): `default`, `workspace-default/`, `wake-pending/`, `usage-*`, `cswitch.log`, `.install-backup/`, and the old `.git` (the install never touches it; retiring it is the PO's step).

Three hooks keep working because the paths do not change:

- **`.bashrc`**: PATH holds `~/.claude-accounts/bin`.
- **herdr popup**: runs `~/.claude-accounts/usage-popup.sh`.
- **statusline**: calls `~/.claude-accounts/record-usage.sh` (must be executable: `[ -x ~/.claude-accounts/record-usage.sh ]`).

## Layout

| Path | What |
|---|---|
| `bin/` | `c`, `c1`, `c2`, `c3`, `cdefault`, `caccount`, `cswitch`, `cwake`, `cautoswitch` |
| `lib.sh` | shared functions |
| `usage-popup.sh`, `record-usage.sh` | herdr usage popup and the statusline cache writer |
| `HANDOFF.md` | setup notes, linked to `~/.claude-accounts/HANDOFF.md` |
| `skill/` | the `claude-accounts` skill, linked as a directory |
| `install.sh` | the installer |

Windows is `windows/`: the PowerShell 7 port of the per-workspace default (`claude-accounts.ps1`) and `CHECKLIST.md`, the PO's Windows check; it is not installed by `install.sh`.

## Tests

`python3 tests/run_suite.py` (see the repo `CLAUDE.md`), or only the files `tests/test_ca_*.py`. Every test uses a temp HOME and stub `herdr`, `claude` and `pgrep`; the real home and the network are never touched.

## Hazards

- **The link target is a working tree.** Checking out a branch without `tools/claude-accounts/` in the main checkout breaks `c1`, `cdefault` and the statusline cache. Rollback: `install.sh --unlink`.
- **`link_shared` (`lib.sh`) runs `rm -rf`** on a real file or directory in `~/.claude-2|3` that is in `SHARED`; only an existing symlink is skipped.
- **`usage-popup.sh` shows the global default**, not the workspace default.
