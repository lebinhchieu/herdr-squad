"""squad-report tasks: aliases, attribution, returns, rework, review wait, PO wait, iterations.

fill(data, c) completes data.json from a Collected. Pure python, read-only.
Free text kept: ticket/escalation titles (cut 120) and FAIL reasons (cut 200); nothing else from messages.
"""
import os
import re
import sys
from bisect import bisect_right
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import squadreport_events as sev  # noqa: E402
from squadledger import key as _key  # noqa: E402
from squadtickets import find_tickets as _find_tickets  # noqa: E402

TOKEN_FIELDS = ("input", "cache_read", "cache_write", "output")
BUCKETS = ("working", "waiting", "blocking", "idle")
BCODE = {"working": "w", "waiting": "a", "blocking": "b", "idle": "i"}
EVENT_TYPES = ("BLOCKED", "ASK", "ANSWER", "FAIL", "HANDIN", "PASS", "DECISION")
DEDUPE_S = 120
TITLE_CUT = 120
REASON_CUT = 200
FLAG_RETURNS = 3
PHASES = ("spawn", "build", "handin", "check_qa_whitebox", "check_qa_blackbox", "returns", "other")
PHASES_NOTE = ("Phases are time windows, not recorded markers: cut by the task events (claim, hand-in, verdict), by messages "
               "for a ticket that has none. spawn = dev turns before the claim or the first "
               "message on the ticket that the dev sent or received (all of them if there is none); build = then until the first HANDIN; handin = dev turns after it; "
               "check_* = QA turns; returns = turns between a FAIL and the next HANDIN, without a QA still checking; other = the rest "
               "(also turns a null phase could not place). null = n/a: no record for that ticket. "
               "Harness start-up before the first turn is not measured.")
MIN_SEGMENT_DEFAULT = 30

_MSG_RE = re.compile(r"^\s*\S+\s+([^\s()]+)(?:\s+\(([^)\s]+)\))?")


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _epoch(s):
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return int((t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp())


def _get(row, *keys):
    for k in keys:
        if isinstance(row, dict):
            for rk in row:
                if str(rk).lower() == k:
                    return row[rk]
        elif hasattr(row, k):
            return getattr(row, k)
    return None


def _clean_tok(t):
    return (t or "").strip().strip("`*").rstrip(":,;.?!")


def _mtype(m):
    return (m.type or "").upper().rstrip(":")


def _recipients(m):
    return [x for x in re.split(r"[,\s]+", m.to or "") if x]


# ---- message parsing -----------------------------------------------------

def _parse_subject(m):
    mt = _MSG_RE.match(m.text or "")
    if mt:
        return _clean_tok(mt.group(1)), _clean_tok(mt.group(2))
    return _clean_tok(m.token), ""


class _Resolver:
    def __init__(self, c, msgs, event_ids=()):
        self.event_ids = set(event_ids)   # `integration` and `promotion` have no digit
        self.names = set(c.agents) | {
            str(_get(r, "agent", "name") or "") for r in (c.roster or [])}
        self.raw = {}      # msg id -> (token, alias)
        order = []
        links = []
        for m in msgs:
            tok, alias = _parse_subject(m)
            tok = tok if self.is_task(tok) else ""
            alias = alias if self.is_task(alias) else ""
            self.raw[id(m)] = (tok, alias)
            for t in (tok, alias):
                if t and t not in order:
                    order.append(t)
            if tok and alias:
                links.append((tok, alias))
        named = {tok for tok, _a in self.raw.values() if tok}   # a number in brackets is often a count, not a task
        named_keys = {_key(t) for t in named}
        named |= {t for t in self.event_ids if _key(t) not in named_keys}
        order += sorted(t for t in named if t not in order)
        self.tickets, self.ticket_dir = _find_tickets(c, order)
        self.order = order
        self.parent = {}
        for t in order:
            self.parent[t] = t
        for t in order:
            nn = self.ticket_nn(t)
            if nn:
                self.parent.setdefault(nn, nn)
                self._union(t, nn)
        for a, b in links:
            self._union(a, b)
        same = {}   # 5 and 05 are one task
        for t in order:
            if t in named:
                self._union(same.setdefault(_key(t), t), t)
        comps = {}
        for t in list(self.parent):
            comps.setdefault(self._find(t), []).append(t)
        self.canon = {}
        self.named = named
        self.aliases = {}
        for members in comps.values():
            tk = [x for x in members if x in self.tickets]
            if tk:
                cid = tk[0]
            else:
                seen = [x for x in order if x in members]
                dig = [x for x in seen if x[:1].isdigit()]
                cid = (dig or seen)[0]
            for x in members:
                self.canon[x] = cid
            self.aliases[cid] = sorted(x for x in members if x != cid and (x in order))

    def is_task(self, t):
        if not t or not re.match(r"^[A-Za-z0-9][\w.-]*$", t):
            return False
        if t.upper() == "STATUS" or t.lower().startswith("squad-") or t in self.names:
            return False
        return t in self.event_ids or any(ch.isdigit() for ch in t)

    def ticket_nn(self, t):
        mt = re.match(r"^(\d+)(?:-.*)?$", t)
        if mt and mt.group(1) in getattr(self, "tickets", {}):
            return mt.group(1)
        return None

    def _find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def _union(self, a, b):
        ra, rb = self._find(a), self._find(b)
        if ra != rb:
            self.parent[rb] = ra

    def task_of(self, m):
        tok = self.raw[id(m)][0]
        return self.canon.get(tok) if tok else None

    def resolve_text(self, s):
        """Canonical id for a roster 'Owns' text naming a ticket, else None."""
        mt = re.search(r"ticket\s*#?\s*([A-Za-z0-9][\w.-]*)", s or "", re.I)
        if not mt:
            return None
        tok = _clean_tok(mt.group(1))
        if tok in self.canon:
            return self.canon[tok]
        if tok in self.tickets:
            return self.canon.get(tok, tok)
        nn = self.ticket_nn(tok)
        if nn:
            return nn
        return tok if any(ch.isdigit() for ch in tok) else None


def _dedupe(msgs, task_of):
    last = {}
    out = []
    for m in sorted(msgs, key=lambda x: x.ts):
        key = (m.frm, _mtype(m), task_of(m))
        if key in last and m.ts - last[key] <= DEDUPE_S:
            continue
        last[key] = m.ts
        out.append(m)
    return out


# ---- attribution ---------------------------------------------------------

class _Ctx:
    def __init__(self, c, res, windows=None, marks=None):
        self.win = windows or {}   # agent -> [(start, end, task)] from the task events
        self.ev = {}       # agent -> ([ts], [task])
        by = {a: list(lst) for a, lst in (marks or {}).items()}
        for m in c.msgs:
            t = res.task_of(m)
            if not t:
                continue
            for who in [m.frm] + _recipients(m):
                by.setdefault(who, []).append((m.ts, t))
        for who, lst in by.items():
            lst.sort(key=lambda x: x[0])
            self.ev[who] = ([x[0] for x in lst], [x[1] for x in lst])
        self.owns = {}
        for r in c.roster or []:
            nm = _get(r, "agent", "name")
            t = res.resolve_text(str(_get(r, "owns") or ""))
            if nm and t:
                self.owns[str(nm)] = t

    def window(self, agent, t, turn=False):
        """The task of the agent's event window at t. A turn on a border is the one that made the event: the window before."""
        for a, b, task in self.win.get(agent, ()):
            if (a < t <= b) if turn else (a <= t < b):
                return task
        return None

    def at(self, agent, t, turn=False):
        task = self.window(agent, t, turn)
        if task:
            return task, "event"
        ts, tasks = self.ev.get(agent, ([], []))
        i = bisect_right(ts, t)
        if i:
            return tasks[i - 1], "message"
        if agent in self.owns:
            return self.owns[agent], "branch"
        return None, "overhead"

    def breaks(self, agent, s, e):
        ts = self.ev.get(agent, ([], []))[0] + [x for w in self.win.get(agent, ()) for x in w[:2]]
        return sorted({x for x in ts if s < x < e})


def _z():
    return {"b": {k: 0 for k in BUCKETS}, "tok": {k: 0 for k in TOKEN_FIELDS}, "cost": 0.0}


def _wall(c):
    return max(0, c.window[1] - c.window[0]) if c.window[0] is not None else 0


def fill(data, c, redact=False):
    cfg = c.cfg or {}
    min_seg = int(cfg.get("min_segment_s", data.get("config", {}).get("min_segment_s", MIN_SEGMENT_DEFAULT)))
    w0, w1 = c.window
    if w0 is None:
        w0 = w1 = 0
    msgs_all = list(c.msgs)
    events = [e for e in getattr(c, "events", None) or [] if isinstance(e.get("task"), str)]
    res = _Resolver(c, msgs_all, {e["task"] for e in events})
    roles = {str(_get(r, "agent", "name") or ""): str(_get(r, "role") or "") for r in c.roster or []}
    roles.update({n: a.role for n, a in c.agents.items() if a.role})
    facts, windows, marks = sev.facts(events, roles, sev.canonical(res.canon, res.named), _epoch)
    ctx = _Ctx(c, res, windows, marks)
    task_of = res.task_of
    dmsgs = _dedupe([m for m in msgs_all if task_of(m) or _mtype(m) in EVENT_TYPES], task_of)

    # -- per-second pieces and turns
    cells = {}
    layers = {"message": 0, "branch": 0, "overhead": 0}
    if events:
        layers["event"] = 0
    nonidle = attributed = 0
    pieces = {}   # agent -> [(s,e,bucket,on,task)]
    for name, tl in c.agents.items():
        out = pieces[name] = []
        for sg in tl.segs:
            if sg.end <= sg.start:
                continue
            on = sg.on if sg.bucket == "blocking" else None
            if sg.bucket == "idle":
                cell = cells.setdefault((None, name), _z())
                cell["b"]["idle"] += sg.end - sg.start
                out.append((sg.start, sg.end, "idle", None, None))
                continue
            pts = [sg.start] + ctx.breaks(name, sg.start, sg.end) + [sg.end]
            for a, b in zip(pts, pts[1:]):
                task, layer = ctx.at(name, a)
                cell = cells.setdefault((task, name), _z())
                cell["b"][sg.bucket] += b - a
                layers[layer] += b - a
                nonidle += b - a
                if task:
                    attributed += b - a
                out.append((a, b, sg.bucket, on, task))
    turn_rows = []   # (task, ts, cost, agent)
    turn_full = []   # (task, ts, agent, tokens, cost)
    total_cost = 0.0
    attr_cost = 0.0
    for name, tl in c.agents.items():
        for t in tl.turns:
            task, _ = ctx.at(name, t.ts, turn=True)
            cell = cells.setdefault((task, name), _z())
            cell["cost"] += t.cost
            for k in TOKEN_FIELDS:
                cell["tok"][k] += int((t.tokens or {}).get(k, 0) or 0)
            total_cost += t.cost
            if task:
                attr_cost += t.cost
            turn_rows.append((task, t.ts, t.cost, name))
            turn_full.append((task, t.ts, name, t.tokens or {}, t.cost))

    # -- messages per task
    by_task = {}
    for m in dmsgs:
        t = task_of(m)
        if t:
            by_task.setdefault(t, []).append(m)
    mention_ts = {}
    for m in msgs_all:
        t = task_of(m)
        if t:
            mention_ts.setdefault(t, []).append(m.ts)
    iters = {}   # task -> iteration of its earliest message
    for m in sorted(msgs_all, key=lambda x: x.ts):
        t = task_of(m)
        if t and t not in iters:
            it = getattr(m, "iteration", None)
            iters[t] = int(it) if it is not None and str(it).lstrip("-").isdigit() else None

    for tid, f in facts.items():
        mention_ts.setdefault(tid, []).extend([f.first, f.last])
    task_ids = set(mention_ts) | {t for (t, _a) in cells if t}
    tasks = []
    returns_total = 0
    passed = 0
    fail_ts = []
    for tid in sorted(task_ids):
        ms = sorted(by_task.get(tid, []), key=lambda x: x.ts)
        handins = [m for m in ms if _mtype(m) == "HANDIN"]
        fails = [m for m in ms if _mtype(m) == "FAIL"]
        verdicts = [m for m in ms if _mtype(m) in ("PASS", "FAIL")]
        passes = [m for m in ms if _mtype(m) == "PASS"]
        passed_at = max((m.ts for m in passes), default=None)
        f = facts.get(tid)
        if f:
            said, handins, fails, verdicts, passed_at = fails, f.handins, f.fails, f.verdicts, f.passed_at
            for x in fails:   # the event has no reason; the FAIL message of the same checker has
                nxt = next((h.ts for h in handins if h.ts > x.ts), float("inf"))
                x.text = next((m.text for m in said if m.frm == x.frm and x.ts - DEDUPE_S <= m.ts < nxt), "FAIL %s %s" % (tid, x.why))
        rl = []
        intervals = []
        for x in fails:
            fail_ts.append(x.ts)
            nxt = next((h.ts for h in handins if h.ts > x.ts), None)
            reason = re.sub(r"^\s*\S+\s+\S+\s*(\([^)]*\))?[:\s-]*", "", x.text or "", count=1)
            reason = re.sub(r"\s+", " ", reason).strip()[:REASON_CUT]
            rl.append({"fail_at": iso(x.ts), "fail_by": x.frm,
                       "handin_at": iso(nxt) if nxt is not None else None,
                       "reason": None if redact else reason})
            if nxt is not None:
                intervals.append((x.ts, nxt))
        intervals.sort()
        merged = []
        for a, b in intervals:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        rework_s = sum(b - a for a, b in merged)

        def rework(who, ts):   # a second QA still checking the failed hand-in does no rework
            checking = "qa" in (getattr(c.agents.get(who), "role", "") or "").lower() and ctx.window(who, ts, turn=True) == tid
            return not checking and any(a <= ts < b for a, b in merged)
        rework_cost = sum(cost for (t, ts, cost, who) in turn_rows if t == tid and rework(who, ts))
        waits = []
        for i, h in enumerate(handins):
            end = handins[i + 1].ts if i + 1 < len(handins) else None
            vs = [v for v in verdicts if v.ts >= h.ts and (end is None or v.ts < end)]
            if vs:
                v = vs[-1]
                waits.append({"handin_at": iso(h.ts), "verdict_at": iso(v.ts),
                              "verdict": _mtype(v), "wait_s": v.ts - h.ts})
            elif not (f and f.auto):   # passed by the evidence check alone: nobody was waited for
                waits.append({"handin_at": iso(h.ts), "verdict_at": None, "verdict": "none",
                              "wait_s": max(0, w1 - h.ts)})
        phases = _phases(tid, turn_full, c.agents, ms, handins, rework, f.claim_ts if f else None)
        cs = [cell for (t, _a), cell in cells.items() if t == tid]
        bs = {k: sum(x["b"][k] for x in cs) for k in BUCKETS}
        tok = {k: sum(x["tok"][k] for x in cs) for k in TOKEN_FIELDS}
        cost = sum(x["cost"] for x in cs)
        times = list(mention_ts.get(tid, []))
        first = min(times) if times else None
        last = max(times) if times else None
        dev = handins[0].frm if handins else None
        if dev is None:
            dev = next((a for a, t in ctx.owns.items() if t == tid), None)
        cyc = passed_at - first if passed_at is not None and first is not None else None
        returns_total += len(fails)
        passed += 1 if passed_at is not None else 0
        tasks.append({
            "id": tid, "aliases": res.aliases.get(tid, []),
            "title": None if redact or tid not in res.tickets else res.tickets[tid][:TITLE_CUT],
            "dev": dev, "status": "passed" if passed_at is not None else "open",
            "iteration": iters.get(tid),
            "window": {"start": iso(first) if first is not None else None,
                       "end": iso(last) if last is not None else None},
            "cycle_s": cyc, "buckets_s": bs, "tokens": tok, "cost_usd": round(cost, 4),
            "returns": len(fails), "flag": len(fails) >= FLAG_RETURNS,
            "returns_list": rl, "phases": phases, "rework_s": rework_s, "rework_cost_usd": round(rework_cost, 4),
            "review_waits": waits})
    data["tasks"] = tasks
    data["phases_note"] = PHASES_NOTE

    # -- matrix
    matrix = []
    for (t, a), cell in sorted(cells.items(), key=lambda kv: (kv[0][0] or "", kv[0][1])):
        tm = sum(cell["b"].values())
        if not tm and not cell["cost"] and not any(cell["tok"].values()):
            continue
        matrix.append({"task": t, "agent": a, "time_s": tm, "buckets_s": dict(cell["b"]),
                       "tokens": dict(cell["tok"]), "cost_usd": round(cell["cost"], 4)})
    data["matrix"] = matrix

    # -- iterations
    span = {}
    for m in msgs_all:
        it = getattr(m, "iteration", None)
        if it is not None and str(it).lstrip("-").isdigit():
            lo, hi = span.get(int(it), (m.ts, m.ts))
            span[int(it)] = (min(lo, m.ts), max(hi, m.ts))
    its = sorted(span)
    it_rows = []
    for n in its:
        s, e = span[n]
        agent_s = 0
        for lst in pieces.values():
            for (a, b, _bk, _on, _t) in lst:
                agent_s += max(0, min(b, e) - max(a, s))
        cost = sum(cs_ for (_t, ts, cs_, _a) in turn_rows if s <= ts <= e)
        it_rows.append({"n": n, "window": {"start": iso(s), "end": iso(e)}, "agent_s": agent_s,
                        "cost_usd": round(cost, 4), "returns": sum(1 for x in fail_ts if s <= x <= e)})
    data["iterations"] = it_rows
    sc = data.setdefault("scope", {})
    sc["iterations"] = its

    # -- PO wait
    items = []
    spans = []
    for esc in c.escalations or []:
        end = esc.answered_at if esc.answered_at is not None else w1
        end = max(end, esc.raised_at)
        spans.append((esc.raised_at, end))
        items.append({"id": esc.id, "title": None if redact else (esc.title or "")[:TITLE_CUT],
                      "raised_at": iso(esc.raised_at),
                      "answered_at": iso(esc.answered_at) if esc.answered_at is not None else None,
                      "wait_s": end - esc.raised_at})
    spans.sort()
    total = 0
    cur = None
    for a, b in spans:
        if cur and a <= cur[1]:
            cur[1] = max(cur[1], b)
        else:
            if cur:
                total += cur[1] - cur[0]
            cur = [a, b]
    if cur:
        total += cur[1] - cur[0]
    wall = _wall(c)
    po_wait = {"count": len(items), "total_s": total,
               "longest_s": max((i["wait_s"] for i in items), default=0),
               "pct_of_elapsed": round(100.0 * total / wall, 1) if wall else 0.0,
               "items": items}

    # -- totals
    tot = data.setdefault("totals", {})
    tot["attributed"] = {
        "time_pct": round(100.0 * attributed / nonidle, 1) if nonidle else 0.0,
        "cost_pct": round(100.0 * attr_cost / total_cost, 1) if total_cost else 0.0,
        "layers": layers}
    tot["returns"] = returns_total
    tot["tasks_passed"] = passed
    tot["cost_per_passed_task_usd"] = round(total_cost / passed, 4) if passed else None
    tot["po_wait"] = po_wait

    # -- agents: segments + events
    by_name = {a.get("name"): a for a in data.get("agents", [])}
    agents_out = list(data.get("agents", []))
    for name, tl in c.agents.items():
        row = by_name.get(name)
        if row is None:
            row = {"name": name, "role": tl.role, "transcript_found": tl.transcript_found, "live": tl.live}
            agents_out.append(row)
        row["segments"] = _segments(pieces.get(name, []), w0, min_seg)
        evs = []
        for m in dmsgs:
            if m.frm == name and _mtype(m) in EVENT_TYPES:
                evs.append([m.ts - w0, _mtype(m), task_of(m)])
        row["events"] = evs
    data["agents"] = agents_out

    # -- legacy transcripts
    if (c.sources or {}).get("harness_origin") is False:
        reasons = sc.setdefault("partial_reasons", [])
        if "no_origin" not in reasons:
            reasons.append("no_origin")
        sc["partial"] = True


def _phase_of(role, ts, first_dev, first_handin, in_rework):
    role = (role or "").lower()
    if in_rework:
        return "returns"
    if "qa" in role:
        return "check_qa_blackbox" if "black" in role else "check_qa_whitebox" if "white" in role else "other"
    if "dev" in role:
        if first_dev is None or ts < first_dev:
            return "spawn"
        if first_handin is None or ts < first_handin:
            return "build"
        return "handin"
    return "other"


def _phases(tid, turn_full, agents, ms, handins, rework, claim_ts=None):
    """Every turn of ticket tid lands in exactly one phase; a phase with no turn is None (n/a), never 0."""
    def is_dev(n):
        return "dev" in (getattr(agents.get(n), "role", "") or "").lower()
    first_dev = min((m.ts for m in ms if is_dev(m.frm) or any(is_dev(r) for r in _recipients(m))), default=None)
    first_dev = min((t for t in (first_dev, claim_ts) if t is not None), default=None)
    first_handin = handins[0].ts if handins else None
    acc = {}
    for (t, ts, name, tokens, cost) in turn_full:
        if t != tid:
            continue
        ph = _phase_of(getattr(agents.get(name), "role", ""), ts, first_dev, first_handin,
                       rework(name, ts))
        cell = acc.setdefault(ph, {"turns": 0, "tokens": {k: 0 for k in TOKEN_FIELDS}, "cost_usd": 0.0})
        cell["turns"] += 1
        for k in TOKEN_FIELDS:
            cell["tokens"][k] += int(tokens.get(k, 0) or 0)
        cell["cost_usd"] += cost
    out = {}
    for ph in PHASES:
        cell = acc.get(ph)
        if cell:
            cell["cost_usd"] = round(cell["cost_usd"], 4)
        out[ph] = cell
    return out


def _segments(pcs, w0, min_seg):
    segs = []
    for (a, b, bk, on, task) in pcs:
        seg = [a - w0, b - w0, BCODE[bk], task, on]
        if segs and segs[-1][1] == seg[0] and segs[-1][2:] == seg[2:]:
            segs[-1][1] = seg[1]
        else:
            segs.append(seg)
    changed = True
    while changed and len(segs) > 1:
        changed = False
        for i, s in enumerate(segs):
            if s[1] - s[0] >= min_seg:
                continue
            # a short segment joins a contiguous neighbour of the SAME bucket; otherwise it is dropped (display
            # only: its seconds are missing from the drawing, never given to another bucket or stretched over a hole)
            if i > 0 and segs[i - 1][1] == s[0] and segs[i - 1][2] == s[2]:
                segs[i - 1][1] = s[1]
            elif i + 1 < len(segs) and segs[i + 1][0] == s[1] and segs[i + 1][2] == s[2]:
                segs[i + 1][0] = s[0]
            del segs[i]
            changed = True
            break
        out = []
        for s in segs:
            if out and out[-1][1] == s[0] and out[-1][2:] == s[2:]:
                out[-1][1] = s[1]
            else:
                out.append(s)
        segs = out
    return segs
