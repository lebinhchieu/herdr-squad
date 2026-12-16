"""squad tickets: ONE rule for the tasks of a scope. The report, the board panel and the scope picker all call it.

scope_tasks(scope_home, repo_root=None, name=None, git=True) -> {"tasks": [row], "source": ..., "dir": ..., "tried": [...]}
The ticket is the scope's own file (ADR 0044): `<scope home>/tasks/NN.md` or `NN-<slug>.md`, and `tasks/issues/NN-*.md`.
One file per number: a file with a `Status:` line beats a notes file of the same number, then the first by name.
Sources, in this order (SOURCES); the first one with at least one task wins:
  scope     <scope home>/tasks/NN.md | NN-*.md, and tasks/issues/NN-*.md
  plan      a plan table (plan.md, tasks/plan.md): id = first cell, title = second cell
A row: id, title, status (first word, lowercase), where (repo-relative posix path), abs (only inside the roots), source.
`repo_root` and `git` are kept for the callers and unused: no ticket is read from the project, so no git call is made.
A row of a file that is no ticket carries `"ticket": False` (the key is absent on a ticket): a number `00` (the design file) or a file with
no `Status:` line and no `## AC` heading. The watchdog never counts such a row as waiting work (ADR 0037, amended 2026-12-16).
find_tickets(c, raw_tokens) stays as a thin adapter ({NN: title}, dir). Never raises; reads at most 30 lines for a status.
"""
import re
from pathlib import Path

SOURCES = ("scope", "plan")
NUM_FILE = re.compile(r"^(\d+)(?:-.*)?\.md$")
NOT_TASK = re.compile(r"\.(coach|summary)\.md$", re.I)   # notes next to a task, never a task
AC_HEADING = re.compile(r"^#{1,6}[ \t]+(?:ACs?\b|Acceptance)", re.M)   # `## AC`: the mark of a ticket that has no `Status:` line
TEXT_MAX = 256 * 1024   # read at most this many bytes of any ticket or plan file


def _text(path):
    try:
        with open(path, "rb") as fh:
            return fh.read(TEXT_MAX).decode("utf-8", errors="replace")
    except OSError:
        return None


def _repo_of(scope_home):
    """The project root: the folder that holds `.claude/squads/...`, or None."""
    for a in Path(str(scope_home)).resolve().parents:
        if a.name == ".claude":
            return a.parent
    return None


def title_of(text, nn, stem=""):
    """First `# ` heading; a leading number is cut only when it equals nn (separator `:` `.` `-` or space optional)."""
    for line in (text or "").splitlines():
        if line.startswith("# "):
            h = line[2:].strip()
            m = re.match(r"^0*(\d+)\s*[:.-]?\s*(.*)$", h)
            if m and int(m.group(1)) == int(nn) and m.group(2):
                return m.group(2)
            return h
    return re.sub(r"^\d+-?", "", stem) or stem


STATUS_LINES = 30   # how far down a ticket file `Status:` may sit (a ticket with a long context block has it at line 20+)
_MD = "*_`"          # markdown the key or the value may be wrapped in: **Status:** ready, __Status__: ready, `ready`


def status_of(text):
    """`Status:` value in the first 30 lines (else the `State:` value), lowercase, first word only. The key may carry markdown:
    `Status:`, `**Status:** ready`, `**Status**: ready`, `- Status: ready`, `> **State:** ready`."""
    lines = (text or "").splitlines()[:STATUS_LINES]
    for key in ("Status", "State"):
        for line in lines:
            m = re.match(r"^[ \t>]*(?:[-*+][ \t]+)?[" + re.escape(_MD) + r"]*" + key + r"[" + re.escape(_MD) + r"]*[ \t]*:[ \t]*(.*)$", line)
            if m:
                v = m.group(1).strip().lstrip(_MD + " \t").lower()
                for phrase in ("handed in", "in progress"):
                    if v.startswith(phrase):
                        return phrase
                w = re.match(r"[^\s,;:(" + re.escape(_MD) + r"]*", v)
                return w.group(0)
    return ""


def _files(folder):
    try:
        fs = [f for f in sorted(Path(folder).iterdir()) if f.is_file() and NUM_FILE.match(f.name) and not NOT_TASK.search(f.name)]
    except OSError:
        return []
    return fs


def _rel(path, root):
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except (ValueError, OSError):
        return None


def _row_text(nn, stem, text, where, source, f=None, roots=()):
    """One row from ticket text. `f` is the file on disk (or None); `abs` is set only when it lies inside the roots."""
    row = {"id": nn, "title": title_of(text, nn, stem), "status": status_of(text), "where": where, "source": source}
    if not any(x.startswith("# ") for x in (text or "").splitlines()):
        row["untitled"] = True   # the title is the file name (the panel shows it in italics)
    if int(nn) == 0 or not (row["status"] or AC_HEADING.search(text or "")):
        row["ticket"] = False   # a design or notes file: it holds no work to wait for
    if f is not None:
        try:
            real = f.resolve()
            if any(real == r or r in real.parents for r in roots):
                row["abs"] = str(real)
        except OSError:
            pass
    return row


def _row(f, root, roots, source):
    nn = NUM_FILE.match(f.name).group(1)
    rel = _rel(f, root) if root else None
    return _row_text(nn, f.stem, _text(f), rel or f.as_posix(), source, f, roots)


def _plan_files(home):
    """Plan candidates in order: plan.md, tasks/plan.md, then iterations/*.md (newest number first)."""
    out = [home / "plan.md", home / "tasks" / "plan.md"]
    try:
        its = [f for f in (home / "iterations").glob("*.md") if f.is_file() and not NOT_TASK.search(f.name) and f.stem.isdigit()]
    except OSError:
        its = []
    return out + sorted(its, key=lambda f: -int(f.stem))


def _plan_rows(scope_home, root):
    for f in _plan_files(Path(str(scope_home))):
        text = _text(f)
        if text is None:
            continue
        rows = []
        for line in text.splitlines():
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            m = re.match(r"^`?#?(\d+)`?$", cells[0]) if cells else None
            if m and len(cells) > 1:
                rows.append({"id": m.group(1).zfill(2), "title": cells[1], "status": "",
                             "where": "plan table, " + f.name, "source": "plan"})
        if rows:
            return rows
    return []


def scope_tasks(scope_home, repo_root=None, name=None, git=True):
    try:
        return _scope_tasks(scope_home, repo_root, name, git)
    except Exception:  # a reader never raises
        return {"tasks": [], "source": None, "dir": None, "tried": [], "looked": []}


def _scope_rows(home, root, roots):
    """Rows of the scope's tasks/ and tasks/issues/: one per number, the file that has a `Status:` line first."""
    best = {}
    for d in (home / "tasks", home / "tasks" / "issues"):
        for f in _files(d):
            r = _row(f, root, roots, "scope")
            old = best.get(r["id"])
            if old is None or (not old["status"] and r["status"]) or (old.get("ticket") is False and r.get("ticket") is not False):
                best[r["id"]] = r
    return list(best.values())


def _scope_tasks(scope_home, repo_root, name, git=True):
    home = Path(str(scope_home))
    root = Path(repo_root).resolve() if repo_root else _repo_of(home)
    roots = [home.resolve().parent.parent if home.parent.name == "scopes" else home.resolve()]
    tried, found = [], (None, [], None)
    for src in SOURCES:
        if src == "scope":
            tried.append(_rel(home / "tasks", root) or (home / "tasks").as_posix())
            rows = _scope_rows(home, root, roots)
            dirr = _rel(home / "tasks", root) or "tasks"
        else:
            rows = _plan_rows(home, root)
            tried.append("plan.md, tasks/plan.md, iterations/")
            dirr = None
        if rows:
            rows.sort(key=lambda r: (len(r["id"]), r["id"]))
            found = (src, rows, dirr)
            break
    src, rows, dirr = found
    return {"tasks": rows, "source": src, "dir": dirr, "tried": tried, "looked": tried}


def find_tickets(c, raw_tokens):
    """Adapter kept for the report: -> ({NN: title}, relative folder or None). `raw_tokens` is unused (no guessing)."""
    r = scope_tasks(c.scope_home, None, getattr(c, "name", None))
    return {t["id"]: t["title"] for t in r["tasks"]}, r["dir"]
