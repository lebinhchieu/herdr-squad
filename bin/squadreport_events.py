"""squad-report facts from the task events (ADR 0050, `squadtask`): hand-ins, verdicts, returns, passed, and who worked on which
task when. Pure. `squadreport_tasks` uses messages only for a task with no hand-in, verdict or merge event (an older scope).

Windows: an agent works on one task at a time. Of its open tasks the current one is the one it delivers next. A worker (Developer, BA,
a Manager of a pair) has a task open from its claim, or from a FAIL or a DECISION on it, to its hand-in; a QA from the hand-in to
its own verdict. Outside a window the caller falls back to messages.
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import squadledger  # noqa: E402

QA_ROLES = ("qa-whitebox", "qa-blackbox")
COORDINATORS = ("team-lead", "manager")
FACTS = ("handin", "pass", "fail", "merged")
INF = float("inf")


def _same_sha(a, b):
    a, b = (a or "").lower(), (b or "").lower()
    return len(a) >= 6 and len(b) >= 6 and (a.startswith(b) or b.startswith(a))


def _mark(e, typ):
    return SimpleNamespace(ts=e["t"], frm=e["by"], type=typ, text="", why=e.get("why") or "")


def _group(events, canon, epoch):
    """{task id: [event]} in time order; each event gets `t` (epoch s)."""
    out = {}
    for e in events:
        t, tid = epoch(e.get("ts")), canon(e.get("task"))
        if t is not None and tid is not None and e.get("ev"):
            out.setdefault(tid, []).append({**e, "t": t, "by": str(e.get("by") or "")})
    for lst in out.values():
        lst.sort(key=lambda e: e["ts"])
    return out


def _worker(e, claimant, role):
    """Who did the work of a hand-in: its sender, but a Team Lead or Manager recording it for the claimant did not."""
    by = e["by"]
    if role(by, e) in COORDINATORS and claimant and claimant != by:
        return claimant
    return by


def _checker_role(e, role):
    """The role a verdict counts for: its slot names the checker, also when the Team Lead records it for a QA."""
    slot = e.get("slot") or e["by"]
    return {"qa-white": "qa-whitebox", "qa-black": "qa-blackbox"}.get(slot) or role(slot) or e.get("role") or ""


def _task(evs, role, qa_since):
    """Facts of one task: handins, fails (one per failed hand-in, the first FAIL), verdicts, passed_at, claim_ts.
    Passed: every QA role that was checking by then (`qa_since`: role -> its first verdict in the scope) has a PASS and no FAIL
    on the last hand-in; or the evidence check, an override or a merge says so."""
    handins, fails, verdicts, by_sha = [], [], [], {}
    cur, claimant, claim_ts, merged, auto = None, None, None, None, False
    for e in evs:
        ev, sha = e["ev"], (e.get("sha") or "").lower() or None
        if ev == "claim":
            claimant, claim_ts = e["by"], e["t"] if claim_ts is None else claim_ts
        elif ev == "handin":
            key = next((k for k in by_sha if _same_sha(k, sha)), sha) or "?%d" % len(handins)
            resent = handins and key == cur and not any(v[0] == "FAIL" for v in by_sha[cur].values())
            cur = key
            by_sha.setdefault(cur, {})
            if not resent:   # the same sha sent again with no FAIL on it is one hand-in
                h = _mark(e, "HANDIN")
                h.frm = _worker(e, claimant, role)
                handins.append(h)
        elif ev in ("pass", "fail"):
            key = next((k for k in by_sha if _same_sha(k, sha)), None) or (sha if ev == "pass" else None) or cur or "?"
            got = by_sha.setdefault(key, {})
            if ev == "fail" and not any(v[0] == "FAIL" for v in got.values()):
                fails.append(_mark(e, "FAIL"))
            slot = e.get("slot") or e["by"]
            got[slot] = (ev.upper(), e["t"], _checker_role(e, role))
            if cur is None:
                cur = key
            if slot == "evidence" and e["by"] == "hook":
                auto = True   # the evidence check, not a review: no wait to measure
            else:
                verdicts.append(_mark(e, ev.upper()))
        elif ev == "merged":
            merged = e["t"]
    got = by_sha.get(cur) or {}
    passes = {s: v for s, v in got.items() if v[0] == "PASS"}
    qa_pass = {v[2] for v in passes.values() if v[2] in QA_ROLES}
    qa_fail = any(v[0] == "FAIL" and v[2] in QA_ROLES for v in got.values())
    need = {r for r, since in qa_since.items() if since <= evs[-1]["t"]}
    passed = ("override" in passes or "evidence" in passes and len(passes) == len(got)
              or bool(qa_pass) and not qa_fail and need <= qa_pass)
    at = max((v[1] for v in passes.values()), default=merged) if passed or merged is not None else None
    return SimpleNamespace(handins=handins, fails=fails, verdicts=verdicts, passed_at=at, claim_ts=claim_ts, auto=auto,
                           first=evs[0]["t"], last=evs[-1]["t"])


def _opens(grouped, role):
    """-> (opens, closes), each {agent: [(t, task)]}."""
    opens, closes = {}, {}
    qas = {e["by"] for evs in grouped.values() for e in evs if e["ev"] in ("pass", "fail") and role(e["by"], e) in QA_ROLES}
    for tid, evs in grouped.items():
        claimant = worker = pending = None
        for e in evs:
            ev, t = e["ev"], e["t"]
            if ev == "claim":
                if worker and worker != e["by"]:
                    closes.setdefault(worker, []).append((t, tid, False))
                claimant = worker = e["by"]
                opens.setdefault(worker, []).append((t, tid))
            elif ev == "handin":
                worker = _worker(e, claimant, role)
                if pending is not None:
                    opens.setdefault(worker, []).append((pending, tid))
                pending = None
                closes.setdefault(worker, []).append((t, tid, True))
                for q in qas:
                    opens.setdefault(q, []).append((t, tid))
            elif ev in ("pass", "fail"):
                if e["by"] in qas:
                    closes.setdefault(e["by"], []).append((t, tid, True))
                if ev == "fail" and worker:
                    pending = None
                    opens.setdefault(worker, []).append((t, tid))
            elif ev == "decision" and pending is None:
                pending = t   # a changed brief: counts only when the worker hands in again before a FAIL
            elif ev == "merged" and worker:
                closes.setdefault(worker, []).append((t, tid, False))
    return opens, closes, qas


def _windows(opens, closes, finite_only):
    """[(start, end, task)] of one agent, in order and apart."""
    points = sorted([(t, 0, tid) for t, tid, _ in closes] + [(t, 1, tid) for t, tid in opens])
    due = {}
    for t, tid, delivered in closes:
        if delivered:
            due.setdefault(tid, []).append(t)
    live, out = {}, []
    for i, (t, is_open, tid) in enumerate(points):
        if is_open:
            live.setdefault(tid, t)
        else:
            live.pop(tid, None)
        end = points[i + 1][0] if i + 1 < len(points) else INF
        if end <= t:
            continue
        nxt = {x: min((d for d in due.get(x, ()) if d > t), default=INF) for x in live}
        if finite_only:
            nxt = {x: d for x, d in nxt.items() if d < INF}
        if not nxt:
            continue
        cur = min(nxt, key=lambda x: (nxt[x], -live[x]))
        if out and out[-1][1] == t and out[-1][2] == cur:
            out[-1] = (out[-1][0], end, cur)
        else:
            out.append((t, end, cur))
    return out


def facts(events, roster_roles, canon, epoch):
    """-> ({task: facts}, {agent: [(start, end, task)]}, {agent: [(t, task)]} the marks an agent made itself)."""
    grouped = _group(events, canon, epoch)

    def role(agent, e=None):
        return roster_roles.get(agent) or ((e or {}).get("role") if (e or {}).get("ev") != "claim" else "") or ""
    qa_since = {}
    for e in (e for evs in grouped.values() for e in evs if e["ev"] in ("pass", "fail")):
        r = _checker_role(e, role)
        if r in QA_ROLES:
            qa_since[r] = min(e["t"], qa_since.get(r, e["t"]))
    tasks = {tid: _task(evs, role, qa_since) for tid, evs in grouped.items() if any(e["ev"] in FACTS for e in evs)}
    opens, closes, qas = _opens(grouped, role)
    windows, marks = {}, {}
    for a in set(opens) | set(closes):
        windows[a] = _windows(opens.get(a, []), closes.get(a, []), a in qas or role(a) in COORDINATORS)
        marks[a] = [(t, tid) for t, tid, delivered in closes.get(a, []) if delivered]
    return tasks, windows, marks


def canonical(ids, named):
    """A function from an event's task to the report's id (`ids`: token -> id): 3 and 03 are one task. `named`: the tokens that
    name a task by themselves, not as an alias."""
    by_key = {squadledger.key(t): ids[t] for t in sorted(named)}
    return lambda task: by_key.get(squadledger.key(task)) if isinstance(task, str) else None
