#!/usr/bin/env python3
"""The lean start's Python half, run by squad-spawn (ADR 0054).

  squadlean.py sync DEST [--claude-md FILE] [SKILL_DIR]...
        make DEST hold exactly these skills (.claude/skills/<name>) and CLAUDE.md. Live agents read DEST, so only a
        changed file is written, each by an atomic rename, and DEST itself is never removed.
  squadlean.py connectors [--no-cache-write] LABEL NAME...
        print the address of each named claude.ai connector, one per line, from `claude mcp list` (the account this
        runs on). A name it does not list, or that needs sign-in, warns on stderr; its address still prints when an
        earlier lookup saw it, because the new session may start on another account.
  squadlean.py settings MCP_JSON [--url U]... [--connector NAME]... [--open 'NAME<tab>TOOL']...
        read a settings JSON on stdin and print it with what a role with connectors needs: allowedMcpServers (the
        connector addresses, then every server of the mcp.json) and the PreToolUse guard that keeps them read only.
  squadlean.py guard TOOL...
        that hook: a claude.ai connector tool not named here is refused (exit 2). squad-spawn adds `|| exit 2`."""
import argparse
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import squadio  # noqa: E402

LIST_TIMEOUT_S = 45
LINE = re.compile(r"^claude\.ai (?P<name>.+?): (?P<url>https?://\S+)(?: \([A-Za-z]+\))? - (?P<status>.*)$")
VAR = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
# What a listed connector may do without lean.json `open_tools`: the tools its server marks readOnly. A connector with
# no list here has every tool refused until it is opened. A tool the server adds later is refused too.
READ_ONLY = {
    "Microsoft 365": (
        "read_resource", "sharepoint_search", "sharepoint_folder_search", "sharepoint_find_site", "outlook_email_search",
        "outlook_calendar_search", "find_meeting_availability", "outlook_find_available_time", "chat_message_search",
        "teams_list_chats", "get_me", "search_people", "teams_list_teams", "teams_list_channels",
        "teams_list_channel_messages", "get_granted_scopes"),
}
GUARDED = "mcp__claude_ai_"  # the prefix of every claude.ai connector tool


def warn(text):
    print("warning: " + text, file=sys.stderr)


def _same(a, b):
    try:
        if stat.S_IMODE(os.stat(a).st_mode) != stat.S_IMODE(os.stat(b).st_mode) or os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as fa, open(b, "rb") as fb:
            return fa.read() == fb.read()
    except OSError:
        return False


def sync(dest, skills, claude_md):
    skills_dir = os.path.join(dest, ".claude", "skills")
    os.makedirs(skills_dir, exist_ok=True)
    # Beside DEST, not inside it: a concurrent spawn's clean-up must not see this one's staged files.
    stage = tempfile.mkdtemp(prefix=".stage-", dir=os.path.dirname(os.path.abspath(dest)))
    try:
        for src in skills:
            shutil.copytree(src, os.path.join(stage, ".claude", "skills", os.path.basename(src)), ignore_dangling_symlinks=True)
        if claude_md:
            shutil.copyfile(claude_md, os.path.join(stage, "CLAUDE.md"))
        want_files, want_dirs = set(), {".claude", os.path.join(".claude", "skills")}
        for root, dirs, files in os.walk(stage):
            rel = os.path.relpath(root, stage)
            for d in dirs:
                want_dirs.add(os.path.normpath(os.path.join(rel, d)))
            for f in files:
                want_files.add(os.path.normpath(os.path.join(rel, f)))
        for rel in sorted(want_dirs):
            path = os.path.join(dest, rel)
            if os.path.isfile(path):
                os.remove(path)
            os.makedirs(path, exist_ok=True)
        for rel in sorted(want_files):
            new, old = os.path.join(stage, rel), os.path.join(dest, rel)
            if _same(new, old):
                continue
            try:
                if os.path.isdir(old):
                    shutil.rmtree(old)
                os.replace(new, old)
            except OSError as e:
                warn(f"could not update {old} ({e.strerror or e}); the old copy stays")
        for root, dirs, files in os.walk(dest, topdown=False):
            rel = os.path.relpath(root, dest)
            for f in files:
                if os.path.normpath(os.path.join(rel, f)) not in want_files:
                    try:
                        os.remove(os.path.join(root, f))
                    except OSError:
                        pass
            for d in dirs:
                if os.path.normpath(os.path.join(rel, d)) not in want_dirs:
                    try:
                        os.rmdir(os.path.join(root, d))
                    except OSError:
                        pass
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def cache_file():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "squad", "connectors.json")


def read_cache():
    try:
        with open(cache_file(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, str)} if isinstance(data, dict) else {}


def write_cache(data):
    path = cache_file()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError as e:
        warn(f"could not write {path} ({e.strerror or e})")


def mcp_list():
    """-> ({name: (url, status)}, None) or (None, why). Run in an empty folder, so no project server is started."""
    claude = shutil.which("claude")
    if not claude:
        return None, "claude is not on PATH"
    # A file, not a pipe: a server process that outlives the timeout would hold a pipe open and hang the read.
    with tempfile.TemporaryDirectory() as empty, tempfile.TemporaryFile() as out:
        try:
            r = subprocess.run([claude, "mcp", "list"], cwd=empty, stdin=subprocess.DEVNULL, stdout=out,
                               stderr=subprocess.DEVNULL, timeout=LIST_TIMEOUT_S)
        except (OSError, subprocess.TimeoutExpired) as e:
            return None, f"`claude mcp list` failed ({type(e).__name__})"
        if r.returncode != 0:
            return None, f"`claude mcp list` exited {r.returncode}"
        out.seek(0)
        text = out.read().decode("utf-8", "replace")
    found = {}
    for line in text.splitlines():
        m = LINE.match(line.strip())
        if m:
            found[m["name"]] = (m["url"], m["status"])
    return found, None


def bare(name):
    return name[len("claude.ai "):] if name.startswith("claude.ai ") else name


def tool_prefix(name):
    """`mcp__<server>__` as Claude Code names a claude.ai connector's tools."""
    server = re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9_-]", "_", "claude.ai " + name)).strip("_")
    return f"mcp__{server}__"


def connectors(label, names, write):
    found, why = mcp_list()
    cache = read_cache()
    seen = dict(cache)
    for name, (url, _) in (found or {}).items():
        seen[name] = url
    done = set()
    for name in names:
        name = bare(name)
        if name in done:
            continue
        done.add(name)
        if found is None:
            problem = f"could not be looked up: {why}"
        elif name not in found:
            problem = "is not a connector of the account in use"
        elif "needs authentication" in found[name][1].lower():
            problem = "needs sign-in on the account in use"
        else:
            problem = None
        if problem:
            warn(f"{label}: connector '{name}' {problem}; skipped")
        if name in seen:
            print(seen[name])
    if write and seen != cache:
        write_cache(seen)


def expand(text):
    return VAR.sub(lambda m: os.environ.get(m[1], m[2] if m[2] is not None else m[0]), text)


def allow(mcp_json, urls):
    out = [{"serverUrl": u} for u in urls]
    for server in json.loads(mcp_json)["mcpServers"].values():
        # Never by serverName: a name Claude Code rejects there (a dot) would spoil the whole settings file.
        if server.get("url"):
            entry = {"serverUrl": expand(server["url"])}
        else:
            entry = {"serverCommand": [expand(x) for x in [server.get("command", "")] + list(server.get("args") or [])]}
        if entry not in out:
            out.append(entry)
    return out


def settings(base, mcp_json, urls, names, opened):
    """`base` plus the allow list and the guard. Anything odd raises, and squad-spawn then starts without connectors."""
    out = json.loads(base)
    out["allowedMcpServers"] = allow(mcp_json, urls)
    allowed = set()
    for name in map(bare, names):
        tools = list(READ_ONLY.get(name, ())) + [t for n, t in (o.split("\t") for o in opened) if bare(n) == name]
        allowed.update(tool_prefix(name) + t for t in tools)
    # disableAllHooks would switch the guard off: it is set false, and the hooks it had switched off are left out.
    hooks = {} if out.get("disableAllHooks") else dict(out.get("hooks") or {})
    out["disableAllHooks"] = False
    argv = [sys.executable, os.path.realpath(__file__), "guard"] + sorted(allowed)
    command = " ".join(shlex.quote(a.replace("\\", "/")) for a in argv) + " || exit 2"
    hooks["PreToolUse"] = list(hooks.get("PreToolUse") or []) + [
        {"matcher": GUARDED + ".*", "hooks": [{"type": "command", "command": command, "timeout": 30}]}]
    out["hooks"] = hooks
    return out


def guard(allowed):
    tool = json.load(sys.stdin)["tool_name"]
    if not tool.startswith(GUARDED) or tool in allowed:
        return 0
    print(f"squad: {tool} is refused: this role's claude.ai connectors are read only. A tool is opened with "
          "`open_tools` in settings/lean.json.", file=sys.stderr)
    return 2


def main(argv):
    squadio.utf8_stdio()
    cmd, args = argv[0], argv[1:]
    if cmd == "sync":
        dest, args = args[0], args[1:]
        claude_md = None
        if args[:1] == ["--claude-md"]:
            claude_md, args = args[1], args[2:]
        sync(dest, args, claude_md)
    elif cmd == "connectors":
        write = args[:1] != ["--no-cache-write"]
        args = args if write else args[1:]
        connectors(args[0], args[1:], write)
    elif cmd == "settings":
        p = argparse.ArgumentParser(prog="squadlean.py settings")
        p.add_argument("mcp_json")
        for flag in ("--url", "--connector", "--open"):
            p.add_argument(flag, action="append", default=[])
        a = p.parse_args(args)
        print(json.dumps(settings(sys.stdin.read(), a.mcp_json, a.url, a.connector, a.open), indent=2))
    elif cmd == "guard":
        return guard(set(args))
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
