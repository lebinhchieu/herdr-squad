"""The live agents, for `squad-watchdog` and `squad-tree`: the roster rows of a home and herdr's agent list.

`herdr agent list` is called by name with a timeout; `sel["herdr_json"]` replaces the call with a recorded file.
Never raises, writes nothing.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

BIN = Path(__file__).resolve().parent
if str(BIN) not in sys.path:
    sys.path.insert(0, str(BIN))
import squadreport  # noqa: E402

TIMEOUT_S = 5
NOT_RUNNING = "herdr not running"
STATUSES = ("working", "idle", "blocked")
ALIASES = {"done": "idle"}  # herdr `done` = a turn finished, waiting for input (seen live); a new word stays "unknown"
TASK_RE = re.compile(r"\b(\d{1,3})\b")


def roster_rows(home):
    try:
        return squadreport._roster(Path(home) / "roster.md")
    except (OSError, ValueError):
        return []


def task_of(owns):
    m = TASK_RE.search(owns or "")
    return m.group(1) if m else None


def parse_herdr(text, ids=False):
    """herdr `agent list` JSON text -> ({name: {status, pane_id, cwd[, bg]}}, None) or (None, reason). `ids`: also session and workspace_id when herdr gives them. Pure."""
    try:
        o = json.loads(text)
        if not isinstance(o, dict):
            raise ValueError
    except ValueError:
        return None, "herdr answered badly"
    if o.get("error"):
        err = o["error"] if isinstance(o["error"], dict) else {}
        return None, NOT_RUNNING if err.get("code") == "server_not_running" else "herdr error"
    agents = (o.get("result") or {}).get("agents")
    if not isinstance(agents, list):
        return None, "herdr answered badly"
    out = {}
    for a in agents:
        if isinstance(a, dict) and a.get("name"):
            st = a.get("agent_status")
            row = {"status": ALIASES.get(st, st) if ALIASES.get(st, st) in STATUSES else "unknown", "pane_id": a.get("pane_id"),
                   "cwd": a.get("cwd")}
            tokens = a.get("tokens")
            bg = tokens.get("bg") if isinstance(tokens, dict) else None
            if isinstance(bg, str) and bg:
                row["bg"] = bg  # herdr-bg's background-shell token (`⏵ 1 shell`); never parsed, the watchdog counts any text
            session = a.get("agent_session")
            extra = (("session", session.get("value") if isinstance(session, dict) else None), ("workspace_id", a.get("workspace_id")))
            for key, v in extra if ids else ():
                if isinstance(v, str) and v:
                    row[key] = v
            out[str(a["name"])] = row
    return out, None


def fetch(sel):
    """-> ({name: info}, None) or (None, reason)."""
    f = sel.get("herdr_json")
    try:
        if f:
            return parse_herdr(Path(f).read_text(encoding="utf-8", errors="replace"), sel.get("ids", False))
        r = subprocess.run(["herdr", "agent", "list"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=TIMEOUT_S)
    except FileNotFoundError:
        return None, NOT_RUNNING if f is None else "herdr file missing"
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, NOT_RUNNING if f is None else "herdr file unreadable"
    got, why = parse_herdr(r.stdout, sel.get("ids", False))
    if got is None and r.returncode != 0 and why == "herdr answered badly":
        why = NOT_RUNNING
    return got, why
