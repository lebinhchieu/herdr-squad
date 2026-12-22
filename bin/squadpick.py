"""Numbered pick lists for squad-start: which squad, then which goal or lone scope.

A light read on purpose: folder names, first lines and mtimes only. No herdr, git, inbox or process call (that is what makes
/squads slow), and no import of the row facts module. Lists go to a stream the caller names (stderr for a pick, stdout for --list).
"""
import os
import re
import time
from pathlib import Path

MAX_TRIES = 3
BRIEF_WIDTH = 60
GOAL_RE = re.compile(r"(?m)^goal:[ \t]*(\S+)")


class PickError(Exception):
    """The pick ended without a choice: `code` is the exit code squad-start gives, `msg` what it says."""

    def __init__(self, msg, code):
        super().__init__(msg)
        self.msg, self.code = msg, code


def is_squad(p):
    return p.is_dir() and any((p / n).is_file() for n in ("process.md", "process.local.md"))


def squads_in(root):
    """The squads under a `.claude/squads` folder, sorted by name; [] when it is missing."""
    try:
        return sorted(p for p in Path(root).iterdir() if is_squad(p))
    except OSError:
        return []


def squads_root(start_dir):
    """The nearest `.claude/squads` that holds a squad, walking up from start_dir; None when there is none."""
    start = Path(start_dir).resolve()
    for d in (start, *start.parents):
        root = d / ".claude" / "squads"
        if squads_in(root):
            return root
    return None


def find_squads(start_dir):
    root = squads_root(start_dir)
    return squads_in(root) if root else []


def newest(path):
    """The newest mtime of a folder and its direct files (not its subfolders' contents)."""
    best = 0.0
    try:
        best = path.stat().st_mtime
        with os.scandir(path) as it:
            for e in it:
                if e.is_file():
                    best = max(best, e.stat().st_mtime)
    except OSError:
        pass
    return best


def first_line(path):
    """The brief: the first line after the heading of goal.md / scope.md, without bold marks."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read(2000).splitlines()
    except OSError:
        return ""
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#"):
            s = s.strip("*").strip()
            return s if len(s) <= BRIEF_WIDTH else s[:BRIEF_WIDTH - 3].rstrip() + "..."
    return ""


def open_dirs(base):
    try:
        return sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("_"))
    except OSError:
        return []


def homes(squad):
    """Open goals, then open lone scopes (a scope with `goal:` is run through its goal, so it is no row), as dicts
    with kind, name, brief, touched (epoch seconds) and path."""
    squad = Path(squad)
    rows = []
    for kind, base in (("goal", "goals"), ("scope", "scopes")):
        for d in open_dirs(squad / base):
            md = d / ("goal.md" if kind == "goal" else "scope.md")
            if kind == "scope":
                try:
                    if GOAL_RE.search(md.read_text(encoding="utf-8", errors="replace")):
                        continue
                except OSError:
                    pass
            rows.append({"kind": kind, "name": d.name, "brief": first_line(md), "touched": newest(d), "path": str(d)})
    return rows


def squad_rows(squads):
    """One row per squad for the squad pick: its name and when its goals or scopes last changed."""
    return [{"kind": "squad", "name": p.name, "brief": "",
             "touched": max(newest(p / "goals"), newest(p / "scopes"), newest(p)), "path": str(p)} for p in squads]


def age(touched, now=None):
    secs = max(0, (time.time() if now is None else now) - touched)
    for unit, step in (("d", 86400), ("h", 3600), ("m", 60)):
        if secs >= step:
            return f"{int(secs // step)}{unit} ago"
    return "just now"


def render(rows, now=None):
    """The numbered list as lines: `  1  goal   squads-ux   2h ago   brief...`."""
    kw = max((len(r["kind"]) for r in rows), default=0)
    nw = max((len(r["name"]) for r in rows), default=0)
    out = []
    for i, r in enumerate(rows, 1):
        line = f"{i:>3}  {r['kind']:<{kw}}  {r['name']:<{nw}}  {age(r['touched'], now):<8}  {r['brief']}"
        out.append(line.rstrip())
    return out


def is_tty(stream):
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def choose(rows, stream_in, stream_err, label="pick"):
    """Print the list on stream_err and read a number from stream_in -> the chosen row. Raises PickError: stdin not a
    terminal (code 2, nothing is asked), empty answer, `q` or end of input (code 1), three bad answers (code 2)."""
    print("\n".join(render(rows)), file=stream_err)
    if not is_tty(stream_in):
        raise PickError("give a name (see the list above)", 2)
    for _ in range(MAX_TRIES):
        stream_err.write(f"{label} 1-{len(rows)} (q to quit): ")
        stream_err.flush()
        answer = stream_in.readline().strip()
        if answer == "" or answer.lower() == "q":
            raise PickError("nothing started", 1)
        if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(rows):
            return rows[int(answer) - 1]
        print(f"not a number from 1 to {len(rows)}: {answer}", file=stream_err)
    raise PickError(f"no valid answer after {MAX_TRIES} tries", 2)
