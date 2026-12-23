"""squad task state: ONE writer for the events of a ticket (design: task-claim-gates tasks/design.md s2-s4).

State is not written into the ticket file. Events are appended to `<squad dir>/task-events/<slug>.jsonl`, one file
per scope (slug = the scope folder name). Words are derived at read time
(`fold`, `word`); the store holds facts only: claim, handin, pass, fail, blocked, decision, merged.

`record` always writes the event and returns the warnings W1-W10 (also saved in the event as `warn`). The commands
`handin`, `pass` and `fail` check first and refuse what cannot be true (ADR 0050): exit 1, nothing written, `--force`
records it anyway. They print who gets the message and its text; the message then only notifies (`_recorded`).
Nothing here raises to a hook. Stdlib only; `fcntl` is optional (mkdir lock when it is missing).
"""
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

import squadledger
import squadtickets

EVENTS = ("claim", "handin", "pass", "fail", "blocked", "decision", "merged")
QA_ROLES = ("qa-whitebox", "qa-blackbox")
# The ticket `Status:` label table (states.md s5): read for a ticket with no events, never written.
LABELS = {"needs-triage": "todo", "needs-info": "todo", "ready-for-agent": "todo", "ready-for-human": "todo",
          "claimed": "in progress", "done": "passed", "wontfix": "wontfix"}
TICKET_FILE = re.compile(r"^(?:ticket-)?(\d+)(?:-.*)?\.md$")
HEX = re.compile(r"\b[0-9a-f]{6,40}\b")
# The one task-id grammar (ticket 12). Copies: the jq filter in squad-log-message and the bash test in squad-spawn;
# tests/test_squadtask.py runs one id table through all three. MSG-3 still says `NN` alone: the two names are tolerated.
TASK_ID = r"[0-9]+|integration|promotion"  # ASCII digits, as the jq and bash copies


def is_task_id(s):
    return isinstance(s, str) and re.fullmatch(TASK_ID, s) is not None


# ---- where things are ----------------------------------------------------------------------------------------

def slug_of(scope_home):
    """The slug of a scope's events: its folder name."""
    return Path(str(scope_home)).name


def squad_dir_of(scope_home):
    p = Path(str(scope_home))
    if p.parent.name == "_done" and p.parent.parent.name == "scopes":  # a finished scope: scopes/_done/<scope>
        return p.parent.parent.parent
    return p.parent.parent if p.parent.name in ("scopes", "goals") else p


def store_path(squad_dir, slug):
    return Path(str(squad_dir)) / "task-events" / (slug + ".jsonl")


def read_events(squad_dir, slug):
    return squadledger.read_records(store_path(squad_dir, slug))


def _now():
    t = datetime.now(timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (t.microsecond // 1000)


def _same_sha(a, b):
    a, b = (a or "").lower(), (b or "").lower()
    return len(a) >= 6 and len(b) >= 6 and (a.startswith(b) or b.startswith(a))


# ---- checkers (D7) -------------------------------------------------------------------------------------------

def _roster_rows(scope_home):
    """-> [(agent, role, status)] of roster.md table rows."""
    try:
        text = (Path(str(scope_home)) / "roster.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) >= 5 and cells[0] not in ("Agent", "---") \
                and not set(cells[0]) <= set("-: "):
            rows.append((cells[0], cells[1], cells[4].lower()))
    return rows


def role_of(scope_home, name):
    """Role of the message sender: the roster row of `name`; else $SQUAD_ROLE when `name` is this process's agent;
    else "" (unknown). The hook runs in the sender's pane, but a manual `from-message` run must not borrow its role."""
    for agent, role, _ in _roster_rows(scope_home):
        if agent == name:
            return role
    return os.environ.get("SQUAD_ROLE", "") if name and name == os.environ.get("SQUAD_NAME") else ""


def _team_without_qa(scope_home):
    """True when scope.md has a decided `team:` with no `qa-white`/`qa-black` token (`none` counts). A missing,
    undecided or unreadable team line is False: the roster rows then decide, as before."""
    try:
        import squadrules
        text = (Path(str(scope_home)) / "scope.md").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^team:[ \t]*(.*\S)[ \t]*$", text, re.M)
        team = squadrules.parse_team(m.group(1) if m else "", "scope.md")
    except (OSError, ValueError, ImportError):
        return False
    return team is not None and "qa-white" not in team and "qa-black" not in team


def checkers(scope_home):
    """-> {"qa": [agent...]}: the QA agents on the roster that are not retired. None live: a team that decided no QA
    (`team:` without `qa-white`/`qa-black`) has [] (the slot is `evidence`, see `slots`); else all the retired QA rows
    (a QA retired after its PASS must not shrink M). No QA row at all: []."""
    rows = _roster_rows(scope_home)
    live = [a for a, role, st in rows if role in QA_ROLES and not st.startswith("retired")]
    if live:
        return {"qa": live}
    if _team_without_qa(scope_home):
        return {"qa": []}
    return {"qa": [a for a, role, _ in rows if role in QA_ROLES]}


def slots(chk):
    """The verdict slots of M: each QA agent, or the one slot `evidence` for a team with no QA (D7)."""
    return list(chk["qa"]) or ["evidence"]


def is_passed(state, chk):
    v = (state or {}).get("verdicts") or {}
    return bool(state) and state.get("sha") is not None and (
        v.get("override") == "PASS" or all(v.get(s) == "PASS" for s in slots(chk)))


# ---- fold (pure) ---------------------------------------------------------------------------------------------

def fold(events):
    """-> {key(task): State}. Same rules as squadledger.build, so old and new data agree."""
    acc = {}
    for e in events:
        t = squadledger.key(e.get("task"))
        if t is None or e.get("ev") not in EVENTS:
            continue
        a = acc.setdefault(t, {"task": e["task"], "owner": None, "claimed": False, "scope": None, "branch": None,
                               "cur": None, "verdicts": {}, "fail_shas": [], "blocked": [], "handin_ts": None,
                               "claim_ts": None, "merged_ts": None, "merged_sha": None, "updated_ts": None,
                               "warns": [], "handin_by": None, "files": False})
        ev, ts, by = e["ev"], e.get("ts"), e.get("by")
        if ts and (a["updated_ts"] is None or ts > a["updated_ts"]):
            a["updated_ts"] = ts
        if e.get("scope") and ev in ("claim", "handin"):
            a["scope"] = e["scope"]
        if e.get("branch") and ev in ("claim", "handin"):
            a["branch"] = e["branch"]
        if ev == "claim":
            a["owner"], a["claimed"], a["claim_ts"] = by, True, ts
        elif ev == "handin":
            if a["owner"] is None:
                a["owner"] = by
            sha = e.get("sha")
            if sha:
                known = list(a["verdicts"])
                a["cur"] = next((k for k in known if _same_sha(k, sha)), sha.lower())
                a["verdicts"].setdefault(a["cur"], {})
            a["handin_ts"], a["handin_by"] = ts, by
            a["files"] = bool(e.get("files"))
            a["blocked"] = [b for b in a["blocked"] if b["by"] != by]
            a["warns"] = []
        elif ev in ("pass", "fail"):
            sha = e.get("sha")
            # a PASS naming a sha no hand-in has keeps that key, so it never counts for the current hand-in (W5);
            # a FAIL still lands on the current one (a FAIL text often names other shas, and failing is the safe side)
            stray = sha.lower() if sha and ev == "pass" else None
            sha = next((k for k in a["verdicts"] if sha and _same_sha(k, sha)), None) or stray or a["cur"] or "?"
            a["verdicts"].setdefault(sha, {})[e.get("slot") or by] = ev.upper()
            if ev == "fail" and sha not in a["fail_shas"]:
                a["fail_shas"].append(sha)
        elif ev == "blocked":
            a["blocked"].append({"by": by, "text": e.get("why") or ""})
        elif ev == "decision":
            a["blocked"] = []
        elif ev == "merged":
            a["merged_ts"], a["merged_sha"] = ts, e.get("sha")
            if e.get("branch"):
                a["branch"] = e["branch"]
        for w in e.get("warn") or []:
            if w not in a["warns"]:
                a["warns"].append(w)
    out = {}
    for t, a in acc.items():
        cur = a["cur"]
        out[t] = {"task": a["task"], "owner": a["owner"], "claimed": a["claimed"], "scope": a["scope"],
                  "branch": a["branch"], "sha": cur, "verdicts": dict(a["verdicts"].get(cur, {})) if cur else {},
                  "returns": len(a["fail_shas"]), "blocked_open": [b["text"] for b in a["blocked"]],
                  "blocked_from": [b["by"] for b in a["blocked"]], "handin_by": a["handin_by"], "files": a["files"],
                  "handin_ts": a["handin_ts"], "claim_ts": a["claim_ts"], "merged_ts": a["merged_ts"],
                  "merged_sha": a["merged_sha"], "updated_ts": a["updated_ts"], "warns": a["warns"][:3]}
    return out


def word(state, chk, blocked_by_open=(), ticket_status=""):
    """State word of one ticket (states.md s2 precedence, first match). No git here: `sha changed after PASS` needs
    the branch tip and is not derived here."""
    if not state:
        if ticket_status == "wontfix":
            return "wontfix"
        if ticket_status in ("claimed", "done"):
            return LABELS[ticket_status]
        return "blocked" if blocked_by_open else "todo"
    if state["merged_ts"]:
        return "merged"
    if is_passed(state, chk):
        return "passed"
    if state["blocked_open"]:
        return "blocked"
    v = state["verdicts"]
    if state["sha"] and any(x == "FAIL" for x in v.values()):
        return "returned"
    if state["sha"] and not chk["qa"]:
        return "in progress"  # no QA: never `checking` (states.md s4); the evidence PASS makes it `passed`
    if state["sha"]:
        n = sum(1 for s in slots(chk) if v.get(s) == "PASS")
        return "checking, %d of %d PASS" % (n, len(slots(chk)))
    if state["claimed"] or state["owner"]:
        return "in progress"
    return "blocked" if blocked_by_open else "todo"


def next_step(state, chk, blocked_by_open=(), ticket_status=""):
    """What an open task waits for -> (text, who): `who` is a list of agent names, the role "team-lead" or "manager", or
    None when nobody can move it now (it waits on another task). None for a merged or dropped task. Pure (ADR 0051)."""
    w = word(state, chk, blocked_by_open, ticket_status)
    st = state or {}
    sha = (st.get("sha") or "")[:10]
    dev = st.get("handin_by") or st.get("owner")
    if w in ("merged", "wontfix"):
        return None
    if w == "passed":
        if st.get("files"):  # nothing to merge, so no merge hook ever records it
            return "passed, no commit to merge: run `squad-task merged %s`" % st["task"], "manager"
        return "passed, not merged", "manager"
    if st.get("blocked_open"):
        return "blocked: " + st["blocked_open"][-1], [b for b in st["blocked_from"] if b][-1:]
    if w == "blocked":
        return "waits on " + ", ".join(blocked_by_open), None
    if w == "returned":
        return "fix the FAIL on " + sha, [dev] if dev else "team-lead"
    if w.startswith("checking"):
        v = st["verdicts"]
        return "check " + sha, [s for s in slots(chk) if v.get(s) != "PASS"]
    if sha:
        return "handed in at %s, evidence not confirmed" % sha, "team-lead"
    if w == "in progress":
        return "build it and hand in", [dev] if dev else "team-lead"
    return "assign it", "team-lead"


# ---- the ticket file: Blocked by, Status -----------------------------------------------------------------------

def ticket_file(scope_home, nn):
    """The scope's own ticket file NN: `tasks/NN.md`, `tasks/NN-<slug>.md` or `tasks/issues/NN-*.md`. Of several files with
    the number, the first that has a `Status:` line (a notes file has none), else the first by name. None when there is none."""
    home = Path(str(scope_home))
    if not str(nn).isdigit():
        return None
    best, best_text = None, ""
    for d in (home / "tasks", home / "tasks" / "issues"):
        try:
            files = sorted(d.iterdir())
        except OSError:
            continue
        for f in files:
            m = TICKET_FILE.match(f.name)
            if m and f.is_file() and int(m.group(1)) == int(nn) and not squadtickets.NOT_TASK.search(f.name):
                text = squadtickets._text(f)
                if text is not None and (best is None or (not squadtickets.status_of(best_text) and squadtickets.status_of(text))):
                    best, best_text = f, text
    return best


def ticket_text(scope_home, repo_root, nn):
    """Text of ticket NN (see `ticket_file`); `repo_root` is unused."""
    f = ticket_file(scope_home, nn)
    return squadtickets._text(f) if f else None


def parse_blocked_by(text):
    for line in (text or "").splitlines()[:30]:
        m = re.match(r"^Blocked by:[ \t]*(.*)$", line, re.I)
        if m:
            lead = re.match(r"\s*#?\d+(?:\s*(?:,|and|&)\s*#?\d+)*", m.group(1), re.I)  # leading numbers only (T21)
            return re.findall(r"\d+", lead.group(0)) if lead else []
    return []


def blocked_by(scope_home, repo_root, nn):
    return parse_blocked_by(ticket_text(scope_home, repo_root, nn))


def open_blockers(ids, states, checkers_by_id):
    """The ids that are neither passed nor merged. `checkers_by_id`: {id: checkers dict}."""
    out = []
    for i in ids:
        st = (states or {}).get(squadledger.key(i))
        if not (st and (st["merged_ts"] or is_passed(st, checkers_by_id[i]))):
            out.append(i)
    return out


# ---- warnings (pure) -------------------------------------------------------------------------------------------

def check(event, before, ctx):
    """-> [warning]. `before`: the folded state of the task (None when no events). ctx: checkers (dict),
    open_blockers (ids), ticket_status (str)."""
    ev, w = event["ev"], []
    before = before or {}
    chk = ctx.get("checkers") or {"qa": []}
    v = before.get("verdicts") or {}
    if ev == "claim":
        for i in ctx.get("open_blockers") or []:
            w.append("W1 started while ticket %s is not yet passed" % i)
        if before.get("owner") and before["owner"] != event.get("by"):
            w.append("W2 already owned by %s" % before["owner"])
        if ctx.get("ticket_status") == "wontfix":
            w.append("W8 ticket is wontfix")
    elif ev == "handin" and not before.get("claimed"):
        w.append("W3 handed in without a claim; owner taken from sender")
    elif ev == "pass":
        slot = event.get("slot")
        if slot is None:
            w.append("W4 not a checker; not counted")
        elif slot == "override":
            if chk["qa"]:
                got = sum(1 for q in chk["qa"] if v.get(q) == "PASS")
                if got < len(chk["qa"]):
                    w.append("W6 passed by hand; %d of %d QAs PASS" % (got, len(chk["qa"])))
            elif v.get("evidence") != "PASS":
                w.append("W6 passed by hand; evidence check not ok")
        elif slot != "evidence":
            sha = event.get("sha")
            if not before.get("sha"):
                w.append("W5 PASS on sha %s but no hand-in is recorded" % (sha or "(none named)"))
            elif sha and not _same_sha(sha, before["sha"]):
                w.append("W5 PASS on a sha that is not the current hand-in: expected %s, got %s; not counted" % (before["sha"], sha))
    elif ev == "merged" and not (before.get("merged_ts") or is_passed(before, chk)):
        w.append("W7 merged before it passed")
    return w


# ---- write -----------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def _locked(path):
    path = Path(str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = str(path) + ".lock"
    if fcntl is not None:
        with open(lock, "a", encoding="utf-8", newline="\n") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)
        return
    held = False
    for _ in range(250):  # 5 s; a lock left by a killed writer is then broken (ADR 0011 D3b)
        try:
            os.mkdir(lock + ".d")
            held = True
            break
        except OSError:
            time.sleep(0.02)
    if not held:
        with contextlib.suppress(OSError):
            os.rmdir(lock + ".d")
    try:
        yield
    finally:
        if held:
            with contextlib.suppress(OSError):
                os.rmdir(lock + ".d")


def _event(scope_home, nn, ev, fields):
    f = {k: v for k, v in fields.items() if v is not None}
    return {"v": 1, "ts": f.get("ts") or _now(), "task": nn, "ev": ev, "by": f.get("by") or os.environ.get("SQUAD_NAME") or "manual",
            "role": f.get("role") if f.get("role") is not None else os.environ.get("SQUAD_ROLE", ""),
            "scope": f.get("scope") or Path(str(scope_home)).name, "sha": f.get("sha"), "branch": f.get("branch"),
            "slot": f.get("slot"), "why": (f["why"].splitlines() or [""])[0][:200] if f.get("why") else None,
            "warn": [], "msg_id": f.get("msg_id"), **{k: f[k] for k in ("via", "files") if f.get(k)}}


def record(scope_home, nn, ev, **fields):
    """Lock, check, append. -> (event or None, [warning]). Never raises; a write error goes to stderr."""
    try:
        return _record(scope_home, nn, ev, fields)
    except Exception as exc:  # a hook must never fail
        print("squad-task: not recorded: %s" % exc, file=sys.stderr)
        return None, []


def _record(scope_home, nn, ev, fields):
    sd, slug = squad_dir_of(scope_home), slug_of(scope_home)
    path = store_path(sd, slug)
    event = _event(scope_home, nn, ev, fields)
    if ev == "pass" and event["slot"] is None:
        return None, check(event, None, {})  # W4: not counted, nothing written, no store touched
    with _locked(path):
        states = fold(read_events(sd, slug))
        before = states.get(squadledger.key(nn))
        chk = checkers(scope_home)
        if ev == "merged" and not (event["sha"] or event["branch"]):
            event["branch"] = (before or {}).get("branch")
        ctx = {"checkers": chk, "ticket_status": ""}
        if ev == "claim":
            text = ticket_text(scope_home, None, nn)
            ctx["ticket_status"] = squadtickets.status_of(text)
            ids = parse_blocked_by(text)
            ctx["open_blockers"] = open_blockers(ids, states, {i: chk for i in ids})
        warns = check(event, before, ctx) + list(fields.get("extra_warn") or [])
        event["warn"] = warns
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event, warns


# ---- no-QA evidence check (D9) ---------------------------------------------------------------------------------

def evidence_check(scope_home, nn, branch=None, sha=None, base=None):
    """D9. -> (ok, problem|None). Runs `squad-evidence check <evidence folder>` on `<scope>/tasks/<NN>/` (the ticket
    path minus `.md`); the evidence is not committed, so no worktree, sha or git is involved (`branch`, `sha` and `base`
    are kept for the callers). Never raises; timeout 20 s. A problem starting with `not run` means the check could not
    run, not that the evidence is wrong."""
    try:
        home = Path(str(scope_home))
        ticket = ticket_file(scope_home, nn)   # none for integration
        if ticket is None:
            return False, "not run (no ticket file for %s in %s)" % (nn, home / "tasks")
        folder = ticket.with_suffix("")
        if not folder.is_dir():
            old = Path(str(folder) + ".evidence")
            folder = old if old.is_dir() else folder
        cmd = [sys.executable, str(Path(__file__).resolve().parent / "squad-evidence"), "check", str(folder)]
        r = subprocess.run(cmd, capture_output=True, encoding="utf-8", timeout=20)
        if r.returncode == 0:
            return True, None
        lines = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
        return False, lines[0] if lines else "exit %d" % r.returncode
    except Exception as exc:  # a hook must never fail
        return False, "not run (%s)" % exc


HANDIN_TASK = re.compile(r"^HANDIN[ \t]+(%s)(?![A-Za-z0-9-])" % TASK_ID)


def handin_gate(scope_home, text):
    """EVID-0 (ADR 0034), the PreToolUse gate on SendMessage. -> the refusal reason, or None to let the message go.
    Refuses a HANDIN only when `squad-evidence check` ran on the ticket's evidence folder and failed. A check that
    could not run, and an old `evidence sha` hand-in, let the message go."""
    m = HANDIN_TASK.match(text or "")
    if not m:
        return None
    nn, h = m.group(1), squadledger.parse_handin(text)
    if h["evidence"]:
        return None
    if not h["sha"]:
        return ("HANDIN %s refused: it names no commit, so the hand-in would be lost. Run `squad-task handin %s --sha HEAD` in your "
                "worktree (`--files` instead of `--sha` when the task has no commit), then send the text it prints." % (nn, nn))
    if is_pair(scope_home):
        return None
    ok, problem = evidence_check(scope_home, nn)
    if ok or problem.startswith(("not checked", "not run")):
        return None
    return ("HANDIN %s refused [EVID-0]: `squad-evidence check` fails on %s: %s. Fix the evidence and send "
            "the HANDIN again. If the check itself is wrong, send `BLOCKED %s: evidence check` to "
            "the Team Lead." % (nn, h["sha"][:9], problem, nn))


# ---- the hook entry --------------------------------------------------------------------------------------------

def _named_sha(text, events):
    """The hand-in sha a verdict text names (shas compare by prefix), else None (= the current one)."""
    known = [e["sha"] for e in events if e.get("ev") == "handin" and e.get("sha")]
    for w in HEX.findall((text or "").lower()):
        for k in known:
            if _same_sha(k, w):
                return k
    for w in HEX.findall((text or "").lower()):  # a sha no hand-in has: check() warns W5
        if re.search(r"\d", w):
            return w
    return None


def _handin(scope_home, nn, sha, branch, extra_warn=(), **base):
    """Record a hand-in; with no QA on the team, the evidence check then fills the one slot `evidence` (D9). Not in a pair:
    there the reviewer's verdict fills it (SIZE-26). -> (event, warnings)."""
    extra, ok = list(extra_warn), False
    if not checkers(scope_home)["qa"] and not is_pair(scope_home):  # with a QA it never runs
        ok, problem = evidence_check(scope_home, nn, branch, sha)
        if not ok:
            extra.append("W9 evidence check failed: " + problem)
    ev, warns = record(scope_home, nn, "handin", sha=sha, branch=branch, extra_warn=extra, **base)
    if ok and ev is not None:
        warns += record(scope_home, nn, "pass", sha=sha, slot="evidence", by="hook", role="hook", msg_id=base.get("msg_id"))[1]
    return ev, warns


def _recorded(scope_home, nn, ev, who, sha):
    """True when `who` already recorded this with the command: the newest hand-in of the task, or the newest verdict of `who`
    on it, came from `squad-task` and is this one. The message then only notifies."""
    evs = [e for e in read_events(squad_dir_of(scope_home), slug_of(scope_home)) if squadledger.key(e.get("task")) == squadledger.key(nn)]
    mine = [e for e in evs if e.get("ev") == "handin"] if ev == "handin" else \
           [e for e in evs if e.get("ev") in ("pass", "fail") and e.get("by") == who]
    e = mine[-1] if mine else {}
    return bool(e.get("via")) and e["ev"] == ev and e.get("by") == who and (sha is None or _same_sha(e.get("sha"), sha))


def from_message(scope_home, rec, role=None):
    """One messages.jsonl record -> events (design 4.1). -> [warning]. ASK, ANSWER, STATUS, evidence hand-ins and
    records with no task id (or a rule id) write nothing."""
    typ, nn, text = rec.get("type"), rec.get("task"), rec.get("text") or ""
    if not isinstance(nn, str) or not isinstance(text, str):
        return []
    if not is_task_id(nn) or typ not in ("HANDIN", "PASS", "FAIL", "BLOCKED", "DECISION"):  # a rule id is no task
        return []
    role = role_of(scope_home, rec.get("from")) if role is None else role
    base = {"by": rec.get("from"), "role": role, "ts": rec.get("ts"), "msg_id": rec.get("msg_id")}
    if typ == "HANDIN":
        h = squadledger.parse_handin(text)
        if h["evidence"] or not h["sha"]:
            return []
        if _recorded(scope_home, nn, "handin", rec.get("from"), h["sha"]):
            return []
        return _handin(scope_home, nn, h["sha"], h["branch"], **base)[1]
    if typ == "DECISION":
        return record(scope_home, nn, "decision", **base)[1]
    if typ == "BLOCKED":
        return record(scope_home, nn, "blocked", why=text, **base)[1]
    slot = rec.get("from") if (role in QA_ROLES or typ == "FAIL") else None  # PASS from a non-QA: W4, no event; FAIL: any sender
    sd = squad_dir_of(scope_home)
    sha = _named_sha(text, read_events(sd, slug_of(scope_home)))
    if _recorded(scope_home, nn, typ.lower(), rec.get("from"), sha):
        return []
    return record(scope_home, nn, typ.lower(), sha=sha, slot=slot, **base)[1]


def hook_output(warnings):
    """The PostToolUse JSON for squad-log-message, or '' when there is nothing to say."""
    if not warnings:
        return ""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                              "additionalContext": "task state warning: " + "; ".join(warnings)}})


# ---- the commands: check, record, name the recipients (ADR 0050) -----------------------------------------------

def is_pair(scope_home):
    """`mode: pair` in scope.md: the Manager's own two subagents build and review (SIZE-25)."""
    try:
        text = (Path(str(scope_home)) / "scope.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return re.search(r"^mode:[ \t]*pair\b", text, re.M) is not None


def _git(repo, *args):
    try:
        r = subprocess.run(["git", "--no-optional-locks", *args], cwd=str(repo), capture_output=True, encoding="utf-8",
                           errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def find_commit(scope_home, ref, repo=None):
    """-> (sha, repo) or (None, None). Looks in `repo`, else the current folder, else (not for a name such as HEAD) the scope's
    worktrees, so a Manager in the project root finds the commit of a second repo too."""
    places = [repo or os.getcwd()]
    if repo is None and HEX.fullmatch(ref.lower()):
        sd = squad_dir_of(scope_home).resolve()
        if len(sd.parents) > 2:
            places += sorted((sd.parents[2] / ".worktrees" / sd.name / slug_of(scope_home)).glob("*"))
    for d in places:
        sha = None if ref.startswith("-") else _git(d, "rev-parse", "--verify", "--quiet", "--short=10", ref + "^{commit}")
        if sha:
            return sha, d
    return None, None


def files_sha(scope_home, nn):
    """The id of a hand-in with no commit -> (id, folder) or (None, folder): a hash of the names and bytes of the files in the
    task's folder. `evidence.md` counts only when it is alone, because the review is written into it after the hand-in."""
    ticket = ticket_file(scope_home, nn)
    folder = ticket.with_suffix("") if ticket else Path(str(scope_home)) / "tasks" / str(nn)
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    files = [p for p in files if p != folder / "evidence.md"] or files
    if not files:
        return None, folder
    h = hashlib.sha1()
    for p in files:
        h.update(p.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha1(p.read_bytes()).digest())
    return h.hexdigest()[:10], folder


def recipients(scope_home, ev, state, me):
    """Who gets the message -> [agent name]: a hand-in goes to the live QAs, else the Team Lead; a verdict to the Developer who
    handed in and the Team Lead (REV-12, REV-13). Live roster rows only, never the sender. A pair sends none."""
    if is_pair(scope_home):
        return []
    live = [(a, role) for a, role, st in _roster_rows(scope_home) if not st.startswith("retired")]
    lead = [a for a, role in live if role == "team-lead"] or [a for a, role in live if role == "manager"]
    if ev == "handin":
        who = [a for a, role in live if role in QA_ROLES] or lead
    else:
        who = [a for a, _ in live if a == (state or {}).get("handin_by")] + lead
    return [a for a in dict.fromkeys(who) if a != me]


def _check_handin(scope_home, nn, opts):
    """-> refusal or None; fills sha, branch, files and warnings in `opts`."""
    if opts.pop("files", None):
        if opts.get("sha"):
            raise ValueError("--files and --sha do not go together")
        opts["sha"], folder = files_sha(scope_home, nn)
        opts["files"] = True
        if not opts["sha"]:
            return "no files in %s" % folder
    else:
        sha, repo = find_commit(scope_home, opts["sha"], opts.get("repo"))
        if not sha:
            return ("no commit %s in %s: run it in the task's worktree or pass --repo DIR; for a task with no commit use --files"
                    % (opts["sha"], opts.get("repo") or os.getcwd()))
        opts["sha"] = sha
        opts.setdefault("branch", _git(repo, "branch", "--show-current") or None)
        main = (_git(repo, "worktree", "list", "--porcelain") or "").splitlines()[:1]
        main = main[0][len("worktree "):] if main else None
        if str(nn).isdigit() and main and _git(repo, "merge-base", "--is-ancestor", sha, _git(main, "rev-parse", "HEAD") or "-") is not None:
            opts["extra_warn"] = ["W10 commit %s is already in the project's checked-out branch: is it this task's work? With no "
                                  "commit of its own, hand in with --files" % sha]
    if not is_pair(scope_home):
        ok, problem = evidence_check(scope_home, nn)
        if not ok and not problem.startswith(("not checked", "not run")):
            return "`squad-evidence check` fails: %s [EVID-0]" % problem
    return None


def _check_verdict(scope_home, nn, ev, opts, states):
    """-> refusal or None. A PASS names the current hand-in, a FAIL any hand-in of the task; nobody passes for another."""
    st, by, slot = states.get(squadledger.key(nn)), opts.get("by") or os.environ.get("SQUAD_NAME"), opts.get("slot")
    if not (st and st["sha"]):
        return "no hand-in of %s is recorded" % nn
    evs = [e for e in read_events(squad_dir_of(scope_home), slug_of(scope_home))
           if e.get("ev") == "handin" and squadledger.key(e.get("task")) == squadledger.key(nn)]
    if ev == "pass":
        if os.environ.get("SQUAD_ROLE") == "dev":
            return "a Developer passes no task"
        if slot in checkers(scope_home)["qa"] and slot != by:
            return "%s's PASS is %s's to give" % (slot, slot)
        if not _same_sha(opts["sha"], st["sha"]):
            return "%s is not the current hand-in, %s is" % (opts["sha"], st["sha"])
    elif not any(_same_sha(e.get("sha"), opts["sha"]) for e in evs):
        return "%s is no hand-in of %s; the current one is %s" % (opts["sha"], nn, st["sha"])
    if evs and evs[-1].get("files") and _same_sha(opts["sha"], st["sha"]) and files_sha(scope_home, nn)[0] != st["sha"]:
        return "the files changed after the hand-in: hand them in again"
    return None


def message_text(scope_home, ev, nn, opts):
    if ev == "handin":
        if opts.get("files"):
            return "HANDIN %s: sha %s of the files in %s (no commit). <what to look at>" % (nn, opts["sha"], files_sha(scope_home, nn)[1])
        return "HANDIN %s: branch %s, commit %s. <how to run it>" % (nn, opts.get("branch") or "(none)", opts["sha"])
    return "%s %s: sha %s. %s" % (ev.upper(), nn, opts["sha"], opts.get("why") or "<your findings file>")


# ---- CLI -------------------------------------------------------------------------------------------------------

USAGE = """usage: squad-task claim   NN --owner AGENT [--branch B]   (NN: a ticket number, integration or promotion)
       squad-task handin  NN --sha S|HEAD [--branch B] [--repo DIR]   or, for a task with no commit:  handin NN --files
       squad-task pass|fail NN --sha S [--slot SLOT] [--why TEXT]
       squad-task passed  NN              (by hand, over the checkers; warns)
       squad-task blocked NN [--why TEXT]
       squad-task merged  NN [--sha S] [--branch B]
       squad-task show    [NN] [--json]
       squad-task from-message            (one messages.jsonl record on stdin)
all take [--scope-home DIR] (default $SCOPE_DIR) and [--by AGENT]. handin, pass and fail print who to send which text to.
Exit 0 ok or warning, 1 refused and nothing recorded (--force records it anyway), 2 usage error."""
OPTS = {"--owner": "owner", "--branch": "branch", "--sha": "sha", "--by": "by", "--slot": "slot", "--why": "why",
        "--repo": "repo", "--scope-home": "scope_home"}


def _parse(argv):
    args, opts, flags = [], {}, set()
    it = iter(argv)
    for a in it:
        if a in OPTS:
            v = next(it, None)
            if v is None:
                raise ValueError("%s needs a value" % a)
            opts[OPTS[a]] = v
        elif a in ("--json", "--files", "--force"):
            flags.add(a[2:])
        elif a.startswith("--"):
            raise ValueError("unknown option %s" % a)
        else:
            args.append(a)
    return args, opts, flags


def _show(scope_home, nn, as_json):
    sd, slug = squad_dir_of(scope_home), slug_of(scope_home)
    states, chk = fold(read_events(sd, slug)), checkers(scope_home)
    keys = [squadledger.key(nn)] if nn else list(states)
    rows = []
    for k in keys:
        st = states.get(k)
        text = ticket_text(scope_home, None, nn or (st or {}).get("task") or k)
        ids = parse_blocked_by(text)
        rows.append({"task": (st or {}).get("task") or nn or k, "word": word(
            st, chk, open_blockers(ids, states, {i: chk for i in ids}), squadtickets.status_of(text)),
            "state": st})
    if as_json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            st = r["state"] or {}
            print("%s  %s  owner %s  sha %s  returns %s  %s" % (
                r["task"], r["word"], st.get("owner") or "-", st.get("sha") or "-", st.get("returns", 0),
                "; ".join(st.get("warns") or [])))
    return 0


def run(argv):
    cmd, rest = (argv[0], argv[1:]) if argv else ("", [])
    try:
        args, opts, flags = _parse(rest)
        if cmd not in ("claim", "handin", "pass", "passed", "fail", "blocked", "merged", "show", "from-message"):
            raise ValueError("unknown command %r" % cmd)
        home = opts.get("scope_home") or os.environ.get("SCOPE_DIR")
        if not home:
            raise ValueError("no --scope-home and no $SCOPE_DIR")
        if cmd == "from-message":
            try:
                rec = json.loads(sys.stdin.read())
            except ValueError:
                return 0  # a hook entry never fails
            out = hook_output(from_message(home, rec) if isinstance(rec, dict) else [])
            if out:
                print(out)
            return 0
        if cmd == "show":
            if len(args) > 1:
                raise ValueError("show takes at most one task")
            return _show(home, args[0] if args else None, "json" in flags)
        if len(args) != 1 or not is_task_id(args[0]):
            raise ValueError("%s needs one task id (a ticket number, integration or promotion), got %r" % (cmd, " ".join(args)))
        nn = args[0]
        if cmd == "claim" and not opts.get("owner"):
            raise ValueError("claim needs --owner")
        if cmd == "handin" and not (opts.get("sha") or "files" in flags):
            raise ValueError("handin needs --sha, or --files for a task with no commit")
        if cmd in ("pass", "fail") and not opts.get("sha"):
            raise ValueError("%s needs --sha, the commit you checked" % cmd)
        ev = {"passed": "pass"}.get(cmd, cmd)
        if ev == "claim":
            opts["by"] = opts.pop("owner")
        if cmd == "passed":  # the manual override (BA): slot `override`
            opts["slot"] = "override"
        elif ev == "pass" and "slot" not in opts:  # a QA's PASS by hand; any other sender gets W4
            opts["slot"] = (opts.get("by") or os.environ.get("SQUAD_NAME") or "manual") \
                if os.environ.get("SQUAD_ROLE", "") in QA_ROLES else None
        elif ev == "fail":
            opts.setdefault("slot", opts.get("by") or os.environ.get("SQUAD_NAME") or "manual")
        if ev == "merged" and not (opts.get("sha") or opts.get("branch")):
            st = fold(read_events(squad_dir_of(home), slug_of(home))).get(squadledger.key(nn)) or {}
            if st.get("files"):
                opts["sha"] = st["sha"]
            elif not st.get("branch"):
                raise ValueError("merged needs --sha or --branch (no branch on record)")
        opts.pop("scope_home", None)
        sends = cmd in ("handin", "pass", "fail")
        if sends:
            if "files" in flags:
                opts["files"] = True
            states = fold(read_events(squad_dir_of(home), slug_of(home)))
            why = None
            if "force" not in flags:
                why = _check_handin(home, nn, opts) if ev == "handin" else _check_verdict(home, nn, ev, opts, states)
            elif opts.pop("files", None):
                raise ValueError("--force needs --sha")
            if why:
                print("refused, nothing recorded: %s" % why, file=sys.stderr)
                return 1
            opts["via"] = "command"
        opts.pop("repo", None)
        if ev == "handin":
            event, warns = _handin(home, nn, opts.pop("sha"), opts.pop("branch", None), **opts)
        else:
            event, warns = record(home, nn, ev, **opts)
    except ValueError as exc:
        print("squad-task: %s\n%s" % (exc, USAGE), file=sys.stderr)
        return 2
    if event is None and not warns:
        return 1
    print(("recorded %s %s" % (ev, nn)) if event else "not recorded")
    for w in warns:
        print("warning: " + w)
    if event and sends:
        opts.update(sha=event["sha"], branch=event["branch"])
        to = recipients(home, ev, states.get(squadledger.key(nn)), event["by"])
        if to:
            print("now send this text with SendMessage, in this turn, to: %s\n%s" % (", ".join(to), message_text(home, ev, nn, opts)))
    return 0
