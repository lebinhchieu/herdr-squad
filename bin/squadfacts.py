"""The facts of a squad's goals and scopes, for `squad-tree` (the /squads pane).

`squads_of(root)` finds the squads. `scope_row` and `goal_row` give one row each: name, kind, goal, goal_label, brief,
status (open|done), closed_at, and the six facts needs_you, stuck, tasks_done, tasks_total, agents_working, last_active
(ISO UTC or None). `unknown` names the sources a fact could not be read from.

Cheap sources only: messages.jsonl, escalations.md, inbox.jsonl, task files, the ledger, file mtimes, two git calls per
squad, one herdr call per `sel`. No transcript is opened. Nothing is written.
"""
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import squadgit
import squadinbox
import squadledger
import squadtask
import squadtickets
import squadtime

HERDR_TIMEOUT_S = 3
FLAT_MESSAGE = "flat squad: not supported"


class Squad:
    """One squad folder: `<repo>/.claude/squads/<name>`."""

    def __init__(self, path):
        self.path = Path(path).resolve()
        self.name = self.path.name
        self.repo_root = self.path.parents[2]

    @property
    def flat(self):
        return not (self.path / "scopes").is_dir() or (self.path / "roster.md").exists()


def _is_squad_dir(d):
    return d.is_dir() and any((d / n).exists() for n in ("process.md", "process.local.md", "scopes", "roster.md"))


def squads_of(root):
    """[Squad] of every squad folder under `<root>/.claude/squads` (no refusal when there are none)."""
    try:
        return [Squad(p) for p in sorted(p for p in (Path(root) / ".claude" / "squads").iterdir() if _is_squad_dir(p))]
    except OSError:
        return []


def _text(path):
    """File text with LF endings, or None."""
    try:
        with open(str(path), encoding="utf-8", errors="replace", newline=None) as f:
            return f.read()
    except OSError:
        return None


def _mtime(path):
    try:
        return os.stat(str(path)).st_mtime
    except OSError:
        return None


def _iso(ts):
    return None if ts is None else datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _brief(text):
    for line in (text or "").splitlines():
        s = line.strip()
        if s.startswith("**"):
            return s.strip("*").strip()
    return ""


def _field(text, name):
    """`name: value` line of scope.md (first one), stripped; '' when absent."""
    for line in (text or "").splitlines():
        m = re.match(r"^%s:[ \t]*(.*)$" % re.escape(name), line)
        if m:
            return m.group(1).strip()
    return ""


def goal_scopes_table(text):
    """The goal.md `## Scopes` table as written: {columns, rows} with stripped cells."""
    rows, on = [], False
    for line in (text or "").splitlines():
        s = line.strip()
        if s.lower().startswith("## "):
            on = s[3:].strip().lower() == "scopes"
            continue
        if on and s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) or c == "" for c in cells) and any(cells):
                continue
            rows.append(cells)
    return {"columns": rows[0] if rows else [], "rows": rows[1:]}


def _roster_names(text):
    names = []
    for line in (text or "").splitlines():
        s = line.strip()
        if s.startswith("|"):
            c = [x.strip() for x in s.strip("|").split("|")]
            if c and c[0] and c[0].lower() != "agent" and not set(c[0]) <= set("-: "):
                names.append(c[0])
    return names


def _herdr_working(sel):
    """-> (set of agent names working now, None) or (set(), 'herdr'). One call per `sel` (memoised in it)."""
    if "_herdr" not in sel:
        sel["_herdr"] = _herdr_read(sel)
    return sel["_herdr"]


def _herdr_read(sel):
    path = sel.get("herdr_json")
    try:
        if path:
            raw = Path(path).read_text(encoding="utf-8")
        else:
            r = subprocess.run(["herdr", "agent", "list"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=HERDR_TIMEOUT_S)
            if r.returncode != 0:
                return set(), "herdr"
            raw = r.stdout
        agents = json.loads(raw)["result"]["agents"]
        return {a["name"] for a in agents if a.get("agent_status") == "working"}, None
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return set(), "herdr"


def _git_facts(squad, sel_repo):
    """Two git calls for the squad -> (refs by scope {scope: newest ts}, merged branch set) or (None, None)."""
    prefix = "squad/%s/" % squad.name
    allr = squadgit.branch_refs(sel_repo, prefix)
    merged = squadgit.branch_refs(sel_repo, prefix, merged_into="main")
    if allr is None or merged is None:
        return None, None
    newest = {}
    for r in allr:
        parts = r["branch"].split("/")
        if len(parts) >= 3 and r["ts"] is not None:
            newest[parts[2]] = max(newest.get(parts[2], 0), r["ts"])
    return newest, {r["branch"] for r in merged}


def _tickets(squad, scope_dir):
    """-> {NN: status} or None when no source has a task. One rule: squadtickets.scope_tasks."""
    found = squadtickets.scope_tasks(scope_dir, squad.repo_root, scope_dir.name)
    if found["source"] is None:
        return None
    return {t["id"]: t["status"] for t in found["tasks"]}


def scope_row(squad, home, status, ctx):
    """One scope row. `ctx`: working (set), merged (set or None), newest (dict or None), herdr_unknown."""
    name = home.name
    unknown = []
    scope_text = _text(home / "scope.md")
    if scope_text is None:
        unknown.append("scope.md")
    roster_text = _text(home / "roster.md")
    if roster_text is None:
        unknown.append("roster.md")
    goal = _field(scope_text, "goal") or None
    row = {"name": name, "kind": "scope", "goal": goal, "goal_label": goal or "no goal", "brief": _brief(scope_text),
           "status": status, "closed_at": None}
    if status == "done":
        ts = _mtime(home)
        if ts is None:
            data = _text(home / "report" / "data.json")
            try:
                ts = squadtime.parse_iso(json.loads(data)["generated_at"])
            except (TypeError, ValueError, KeyError):
                ts = None
        row["closed_at"] = _iso(ts) if ts is not None else "unknown"
    # messages and the ledger
    msg_path = home / "messages.jsonl"
    records = squadledger.read_records(str(msg_path)) if msg_path.exists() else None
    if records is None:
        unknown.append("messages.jsonl")
        records = []
    ledger = squadledger.build(records)
    # tickets: x of y done, stuck
    tickets = _tickets(squad, home)
    if tickets is None:
        unknown.append("tickets")
        tickets = {}
    if ctx["merged"] is None:
        unknown.append("git")
    # task events (design s3): a ticket with events counts by its state, else by the ledger
    states = squadtask.fold(squadtask.read_events(squadtask.squad_dir_of(home), squadtask.slug_of(home)))
    done_keys = {squadledger.key(k) for k, s in tickets.items() if s.startswith("done")}
    for r in ledger:
        if ctx["merged"] and r.get("branch") in ctx["merged"]:
            done_keys.add(squadledger.key(r["task"]))
    for k, st in states.items():
        if st["merged_ts"] or (st["sha"] and ctx["merged"] and st["branch"] in ctx["merged"]):
            done_keys.add(k)
    all_keys = {squadledger.key(k) for k in tickets}
    facts = {squadledger.key(r["task"]): (r.get("blocked"), r.get("returns"), r.get("verdicts")) for r in ledger}
    facts.update({k: (st["blocked_open"], st["returns"], st["verdicts"]) for k, st in states.items()})
    stuck = 0
    for k, (blocked, returns, v) in facts.items():
        if k in done_keys:
            continue
        if blocked or (returns and not (v and all(x == "PASS" for x in v.values()))):
            stuck += 1
    # needs you: open questions and unread items of this scope (inbox files only)
    needs = None
    if (home / "escalations.md").exists() or (home / "inbox.jsonl").exists():
        try:
            c = squadinbox.snapshot(str(home), write=False)["counts"]
            needs = c["answer_open"] + c["read_open"]
        except Exception:
            unknown.append("inbox")
    else:
        unknown.append("inbox")
    # agents working now
    working = None
    if ctx["herdr_unknown"]:
        unknown.append("herdr")
    else:
        working = len(set(_roster_names(roster_text)) & ctx["working"])
    # last active: newest message, branch commit, or file mtime (no transcript is read)
    times = [squadtime.parse_iso(r.get("ts")) for r in records]
    times += [_mtime(home / n) for n in ("messages.jsonl", "inbox.jsonl", "escalations.md", "scope.md")]
    if ctx["newest"] and name in ctx["newest"]:
        times.append(ctx["newest"][name])
    times = [t for t in times if t is not None]
    last = max(times) if times else None
    row.update(needs_you=needs, stuck=stuck, tasks_done=len(done_keys & all_keys),
               tasks_total=len(all_keys), agents_working=working, last_active=_iso(last))
    row["unknown"] = unknown
    return row


def goal_row(squad, home, status, scope_rows):
    text = _text(home / "goal.md")
    unknown = [] if text is not None else ["goal.md"]
    row = {"name": home.name, "kind": "goal", "goal": home.name, "goal_label": "", "brief": _brief(text),
           "status": status, "closed_at": None,
           "scopes_count": len(scope_rows)}
    if status == "done":
        ts = _mtime(home)
        row["closed_at"] = _iso(ts) if ts is not None else "unknown"

    def total(k):
        vals = [r[k] for r in scope_rows if r[k] is not None]
        return sum(vals) if vals or not scope_rows else None
    row.update(needs_you=total("needs_you"), stuck=total("stuck"), tasks_done=total("tasks_done"),
               tasks_total=total("tasks_total"), agents_working=total("agents_working"))
    las = [r["last_active"] for r in scope_rows if r["last_active"]]
    row["last_active"] = max(las) if las else None
    row["unknown"] = unknown
    return row


def _dirs(d):
    try:
        return sorted(p for p in d.iterdir() if p.is_dir() and not p.name.startswith("_"))
    except OSError:
        return []


def _ctx(squad, sel):
    working, herdr_unknown = _herdr_working(sel)
    newest, merged = _git_facts(squad, squad.repo_root)
    return {"working": working, "herdr_unknown": bool(herdr_unknown), "newest": newest, "merged": merged}
