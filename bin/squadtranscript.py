"""Claude Code transcript readers shared by squad-usage and squad-report. Pure functions, stdlib only.

Env: CLAUDE_CONFIG_DIR (default ~/.claude).
"""
import glob
import json
import os
import re
from datetime import datetime
from pathlib import Path

CACHE_TTL_S = 3600           # the 1h cache lifetime
EXPIRY_MIN_WRITE = 10_000    # a cache write this big after a gap counts as an expiry
TOKEN_FIELDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
WORKTREES = "--worktrees-"


def config_dir():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def projects_glob(pattern):
    """Transcript paths under projects/, symlinks resolved and deduped: ~/.claude-2/projects links to ~/.claude/projects."""
    return sorted({os.path.realpath(p) for p in glob.glob(str(config_dir() / "projects" / pattern))})


def find_transcript(session):
    hits = projects_glob(f"*/{session}.jsonl")
    return Path(hits[0]) if hits else None


def retired_agents(log, known):
    """Agents with a `spawn` row in usage-events.jsonl and no name in `known` (the roster's agents): the retired ones.
    Returns [{"name", "role", "sessions"}] in order of first spawn; sessions are newest first, one name is one agent.
    A missing or unreadable log, a corrupt or non-object line, or a spawn without a name gives none of it."""
    try:
        lines = Path(log).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    out = {}
    for line in lines:
        try:
            o = json.loads(line)
        except ValueError:
            continue
        name = o.get("agent") if isinstance(o, dict) and o.get("rule") == "spawn" else None
        if not isinstance(name, str) or not name or name in known:
            continue
        a = out.setdefault(name, {"name": name, "role": "", "sessions": []})
        if isinstance(o.get("role"), str) and o["role"]:
            a["role"] = o["role"]
        if isinstance(o.get("session"), str) and o["session"]:
            a["sessions"].insert(0, o["session"])
    return list(out.values())


def agent_name(path, limit=50):
    """The agentName of a transcript's `agent-name` record (written at the top), or None."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for _, line in zip(range(limit), f):
            if '"agent-name"' in line:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") == "agent-name":
                    return o.get("agentName")
    return None


def agent_sessions(name, roster_path):
    """Transcripts of agent `name`: only the project dirs of its roster session (and the squad's main dir) and of its worktree.
    Another squad's agent of the same bare name lives in another project dir and is never read. Returns (paths, certain)."""
    if not roster_path:
        return [], False
    base = Path(roster_path).parent.name.split(WORKTREES)[0]
    projects = config_dir() / "projects"
    dirs = {base, Path(roster_path).parent.name}
    dirs |= {d.name for d in projects.glob(base + WORKTREES + "*") if d.name.endswith("-" + name)}
    out = []
    for d in sorted(dirs):
        for p in projects_glob(f"{d}/*.jsonl"):
            if agent_name(p) == name:
                out.append(p)
    return out, True


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def is_expiry(a, b):
    return (b["ts"] - a["ts"]).total_seconds() > CACHE_TTL_S and b["write"] >= EXPIRY_MIN_WRITE


def read_lines(path):
    """The JSON objects of one transcript file; a line that is not a JSON object is skipped."""
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict):
            yield o


def _file_records(path, side_file):
    last = None  # the real cost-state record carries no timestamp: it takes that of the record before it
    for o in read_lines(path):
        if o.get("type") == "cost-state" and "timestamp" not in o:
            if last:
                yield {**last, "kind": "other", "side": side_file, "origin": None, "msg_id": None, "model": None,
                       "usage": None, "cmds": [], "cost_state": {k: v for k, v in o.items() if k != "type"},
                       "uuid": None, "effort": None}
            continue
        try:
            dt = parse_ts(o["timestamp"])
            ts = int(dt.timestamp())
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        m = o.get("message")
        m = m if isinstance(m, dict) else {}
        kind = o.get("type")
        kind = kind if kind in ("assistant", "user", "system") else "other"
        cmds = []
        if kind == "assistant" and isinstance(m.get("content"), list):
            for b in m["content"]:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                    c = (b.get("input") or {}).get("command") if isinstance(b.get("input"), dict) else None
                    if isinstance(c, str):
                        cmds.append(c)
        cs = {k: v for k, v in o.items() if k != "type"} if o.get("type") == "cost-state" else None
        last = {"ts": ts, "dt": dt}
        yield {"ts": ts, "kind": kind, "side": side_file or bool(o.get("isSidechain")),
               "origin": o.get("origin") if isinstance(o.get("origin"), dict) else None,
               "msg_id": m.get("id") if kind == "assistant" else None,
               "model": m.get("model"), "usage": m.get("usage") if isinstance(m.get("usage"), dict) else None,
               "cmds": cmds, "cost_state": cs if isinstance(cs, dict) else None,
               # for read_session: exact time, record uuid, effort
               "dt": dt, "uuid": o.get("uuid"), "effort": o.get("effort") or m.get("effort")}


def iter_records(path):
    """Every timestamped record of a session file, then of its subagents/*.jsonl (side=True), as plain dicts.
    Unknown or malformed lines are skipped."""
    yield from _file_records(path, False)
    for sub in sorted(glob.glob(str(Path(path).with_suffix("") / "subagents" / "*.jsonl"))):
        yield from _file_records(sub, True)


def context_of(usage):
    """The context size of one `usage` dict: input + cache read + cache creation. After an advisor call those top-level
    numbers add up both passes of the main model, so with more than one `message` entry in `iterations` the last one is
    the context. An `advisor_message` entry is the advisor's own context and never counts."""
    its = usage.get("iterations")
    passes = [i for i in its if isinstance(i, dict) and i.get("type") == "message"] if isinstance(its, list) else []
    u = passes[-1] if len(passes) > 1 else usage
    return sum(u.get(f, 0) for f in TOKEN_FIELDS[:3])


def read_session(path):
    """Per-turn rows of a session and of its subagents/*.jsonl (flagged side), plus the compaction count of the session itself.
    A message spans several lines whose usage only grows: keep the max per field."""
    turns = {}
    boundaries = summaries = 0
    for o in read_lines(path):  # compaction markers may carry no timestamp, so they are counted off the raw lines
        if o.get("isCompactSummary"):
            summaries += 1
        elif o.get("type") == "system" and o.get("subtype") == "compact_boundary":
            boundaries += 1
    for r in iter_records(path):
        u = r["usage"]
        if r["kind"] != "assistant" or not u or r["model"] == "<synthetic>":
            continue
        t = turns.setdefault(r["msg_id"] or r["uuid"], {"side": r["side"], **dict.fromkeys(TOKEN_FIELDS, 0)})
        t["side"] = t["side"] and r["side"]
        for f in TOKEN_FIELDS:
            t[f] = max(t[f], u.get(f, 0))
        if "iterations" in u:
            t["iterations"] = u["iterations"]
        if "ts" not in t or r["dt"] >= t["ts"]:
            t.update(ts=r["dt"], model=r["model"], effort=r["effort"])
    for t in turns.values():
        t["ctx"] = context_of(t)
        t.pop("iterations", None)
        t["write"], t["out"] = t["cache_creation_input_tokens"], t["output_tokens"]
    rows = sorted(turns.values(), key=lambda t: t["ts"])
    # one compaction may leave both a boundary and a summary line
    return rows, max(boundaries, summaries)


PROMPT_HEAD = 40  # characters of a first prompt that identify it in the transcript


def prompt_head(text):
    """The part of a prompt that `prompt_seen` looks for: its first line, at most PROMPT_HEAD characters."""
    return (text or "").strip().split("\n", 1)[0][:PROMPT_HEAD]


def prompt_seen(session, head):
    """Did the session receive the prompt that starts with `head`? -> "seen", "missing" (the transcript exists, the prompt
    is not in it: something else woke the session while the prompt still sat in the input box) or "none" (no transcript
    yet). A raw-line search: Claude writes JSON with raw non-ASCII, so json.dumps(ensure_ascii=False) gives the same escapes."""
    path = find_transcript(session) if session and head else None
    if path is None:
        return "none"
    esc = json.dumps(head, ensure_ascii=False)[1:-1]
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "none"
    return "seen" if esc in text else "missing"


SUBAGENT_QUIET_S = 1800     # a subagent whose transcript has not moved this long is taken as gone (a crash leaves no notice)
TASK_ID = re.compile(r"<task-id>([A-Za-z0-9_-]+)</task-id>")


def _texts(content):
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for b in content:
            if isinstance(b, dict):
                if isinstance(b.get("text"), str):
                    yield b["text"]
                if b.get("type") == "tool_result":
                    yield from _texts(b.get("content"))


def subagent_running(path, now=None):
    """The id of a subagent the main thread of transcript `path` started and has not heard back from, else None.
    Foreground: an Agent/Task tool_use with no tool_result yet. Background: a tool_result whose toolUseResult says
    `async_launched` (its agentId), until a `<task-notification>` naming that id (completed, failed or killed). One that
    went quiet (its subagents/agent-<id>.jsonl, else its start, older than SUBAGENT_QUIET_S) does not count."""
    now = now if now is not None else datetime.now().timestamp()
    calls, bg = {}, {}  # tool_use id -> start ts; agent id -> start ts
    for o in read_lines(path):
        if o.get("isSidechain"):
            continue
        ts = parse_ts(o["timestamp"]).timestamp() if isinstance(o.get("timestamp"), str) else now
        msg, att = o.get("message"), o.get("attachment")
        content = msg.get("content") if isinstance(msg, dict) else None
        if isinstance(att, dict) and att.get("type") == "queued_command":
            content = att.get("prompt")
        for b in content if isinstance(content, list) else ():
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task"):
                calls[b.get("id")] = ts
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                calls.pop(b.get("tool_use_id"))
                r = o.get("toolUseResult")
                if isinstance(r, dict) and r.get("status") == "async_launched" and r.get("agentId"):
                    bg[r["agentId"]] = ts
        for t in _texts(content):
            for aid in TASK_ID.findall(t):
                bg.pop(aid, None)
    side = Path(str(path)[:-len(".jsonl")]) / "subagents"  # <session>/subagents/agent-<id>.jsonl
    for aid, start in list(bg.items()) + [(k, v) for k, v in calls.items()]:
        f = side / ("agent-%s.jsonl" % aid)
        try:
            last = f.stat().st_mtime
        except OSError:
            last = start
        if now - last < SUBAGENT_QUIET_S:
            return aid
    return None


def new_work(session, since):
    """Did the main thread of `session` get, after `since`, a prompt that is not the watchdog's cold-cache or sleep one? Only a record with an
    `origin.kind` counts (a typed, peer, task or plugin message): a tool result, a system reminder and a skill body have none."""
    path = find_transcript(session) if session else None
    for o in read_lines(path) if path else ():
        att, msg = o.get("attachment"), o.get("message")
        if o.get("isSidechain"):
            continue
        if o.get("type") == "user" and isinstance(msg, dict):
            origin, body = o.get("origin"), msg.get("content")
        elif o.get("type") == "attachment" and isinstance(att, dict) and att.get("type") == "queued_command":
            origin, body = att.get("origin"), att.get("prompt")
        else:
            continue
        if not (isinstance(origin, dict) and origin.get("kind")):
            continue
        if isinstance(body, list):
            body = "".join(str(b.get("text", "")) for b in body if isinstance(b, dict) and b.get("type") == "text")
        try:
            ts = parse_ts(o["timestamp"]).timestamp()
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if ts > since and not str(body or "").startswith(("COLD CACHE: ", "SLEEP: ")):
            return True
    return False


def main_session(session):
    """Is `session` one that runs in a pane? Its transcript exists and was not written by `claude -p` or the SDK: such a run
    started from an agent's shell inherits HERDR_PANE_ID, so herdr may report it as the pane's session."""
    path = find_transcript(session) if session else None
    if path is None:
        return False
    entry = next((o["entrypoint"] for o in read_lines(path) if isinstance(o.get("entrypoint"), str)), "")
    return not entry.startswith("sdk")


if __name__ == "__main__":
    import sys
    # squadtranscript.py subagent-running <session>: prints the id of a running subagent, or nothing (squad-respawn)
    if len(sys.argv) == 3 and sys.argv[1] == "subagent-running":
        path = find_transcript(sys.argv[2]) if sys.argv[2] else None
        aid = subagent_running(path) if path else None
        if aid:
            print(aid)
        sys.exit(0)
    # squadtranscript.py prompt-seen <session> <prompt text>: prints seen | missing | none (squad-spawn's start check)
    if len(sys.argv) == 4 and sys.argv[1] == "prompt-seen":
        print(prompt_seen(sys.argv[2], prompt_head(sys.argv[3])))
        sys.exit(0)
    # squadtranscript.py new-work <session> <epoch> | main-session <session>: prints yes, or nothing (squad-respawn)
    if len(sys.argv) == 4 and sys.argv[1] == "new-work" or len(sys.argv) == 3 and sys.argv[1] == "main-session":
        if new_work(sys.argv[2], float(sys.argv[3])) if sys.argv[1] == "new-work" else main_session(sys.argv[2]):
            print("yes")
        sys.exit(0)
    print("usage: squadtranscript.py prompt-seen <session> <prompt text> | subagent-running <session> | new-work <session> <epoch> | "
          "main-session <session>", file=sys.stderr)
    sys.exit(2)
