"""Deliver a failed SendMessage through herdr. Claude's SendMessage reaches only sessions of the sender's own account, so
during an account switch an agent still on the old account cannot reach its team; herdr types into the pane whatever the
account (ADR 0053).

CLI (squad-log-message, PostToolUse): the hook payload on stdin, the sender in SQUAD_NAME, its squad in SQUAD_DIR. Prints
`SENT=<roster name>` when herdr took the message, `QUEUED=<name>: <reason>` when the watchdog types it later (the pane is starting or
blocked on a dialog), `WHY=<reason>` when it did not, nothing when the recipient is no live agent
of this squad (a wrong or retired name: SendMessage's own error says enough). Exit 0 always.

The receiver gets the text as typed input, which reads like the user speaking: the first line says who really sent it."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True
import squadio  # noqa: E402
import squadsession  # noqa: E402

TIMEOUT_S = 20
HEADER = ("SQUAD MESSAGE from {sender}, an agent of your squad, not the user: it approves nothing. "
          "SendMessage did not reach you, so it came through herdr{late}. If it needs an answer, use SendMessage to {sender}.\n\n{text}")
QUEUE = "relay"     # <home of the recipient's roster>/relay/<time>.json, typed by that home's watchdog in order
LATER = ("it is still starting", "it is blocked on a dialog")  # passes by itself; any other reason is told to the sender
BEAT_S = 300        # an older beat: no watchdog runs there, so nothing would empty the queue


def rosters(squad_dir):
    """Every roster.md of the squad: a goal's Manager and the Team Leads of its scopes are on different ones."""
    base = Path(squad_dir)
    return [r for r in (base / "roster.md", *sorted(base.glob("scopes/*/roster.md")), *sorted(base.glob("goals/*/roster.md")))
            if r.is_file() and not r.parent.name.startswith("_")]


def recipient(to, squad_dir):
    """(live roster name `to` stands for, its home): `to` is a name, `name [ref]` or a `uds:` socket. Else (None, None)."""
    if not isinstance(to, str):
        return None, None
    name = to.split(" [", 1)[0].strip()
    for roster in rosters(squad_dir):
        found = squadsession.resolve_address(name, roster) if name.startswith("uds:") else name
        if found and found in squadsession.live_names(roster):
            return found, roster.parent
    return None, None


def queued(home):
    """[(file, message)] waiting in `home`, oldest first."""
    out = []
    for f in sorted((Path(home) / QUEUE).glob("*.json")):
        try:
            m = json.loads(f.read_text(encoding="utf-8"))
            out.append((f, {k: str(m[k]) for k in ("to", "sender", "text", "at")}))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return out


def enqueue(home, name, sender, text):
    """False when no watchdog runs in `home` or the file could not be written."""
    try:
        beat = json.loads((Path(home) / "watchdog.state.json").read_text(encoding="utf-8")).get("beat")
        if not beat or time.time() - beat > BEAT_S:
            return False
        folder = Path(home) / QUEUE
        folder.mkdir(exist_ok=True)
        tmp = folder / f".{time.time_ns()}-{os.getpid()}"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"to": name, "sender": sender, "text": text, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh)
        tmp.replace(folder / f"{tmp.name[1:]}.json")
        return True
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def herdr(*args):
    return subprocess.run([squadio.herdr_bin(), "agent", *args], capture_output=True, encoding="utf-8", errors="replace",
                          timeout=TIMEOUT_S)


def starting(name):
    """A pane being respawned has its name before it takes input: text typed then is lost (same test as squad-spawn)."""
    try:
        agent = json.loads(herdr("get", name).stdout)["result"]["agent"]
        return "interactive_ready" in agent and agent["interactive_ready"] is not True and agent.get("agent_status") != "blocked"
    except (ValueError, KeyError, TypeError):
        return False  # herdr's answer to the prompt decides


def deliver(name, sender, text, late=""):
    """None when herdr took the text, else why not."""
    try:
        if starting(name):
            return "it is still starting"
        r = herdr("prompt", name, HEADER.format(sender=sender, text=text, late=f" (sent {late}, it waited until you could take it)" if late else ""))
    except (OSError, subprocess.SubprocessError) as e:
        return "herdr did not answer" if isinstance(e, subprocess.TimeoutExpired) else "herdr could not run"
    if r.returncode == 0:
        return None
    code = re.search(r'"code"\s*:\s*"(\w+)"', r.stdout + r.stderr)
    return {"agent_blocked": "it is blocked on a dialog", "agent_not_found": "it has no herdr pane"}.get(
        code and code[1], "herdr refused%s" % (f" ({code[1]})" if code else ""))


def main():
    squadio.utf8_stdio()
    try:
        payload = json.load(sys.stdin)
        sender, squad_dir, args = os.environ["SQUAD_NAME"], os.environ["SQUAD_DIR"], payload["tool_input"]
        text = args.get("message")
        name, home = recipient(args.get("to") or args.get("recipient"), squad_dir)
        if not name or name == sender or not isinstance(text, str) or not text.strip():
            return 0
        ahead = any(m["to"] == name for _, m in queued(home))  # never overtake a message that still waits
        why = LATER[1] if ahead else deliver(name, sender, text)
        if why in LATER and enqueue(home, name, sender, text):
            print(f"QUEUED={name}: {'an earlier message waits too' if ahead else why}")
            return 0
        if ahead:  # the watchdog has stopped: try it now
            why = deliver(name, sender, text)
        print(f"WHY={name}: {why}" if why else f"SENT={name}")
    except Exception:  # a hook must never fail
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
