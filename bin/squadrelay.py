"""Deliver a failed SendMessage through herdr. Claude's SendMessage reaches only sessions of the sender's own account, so
during an account switch an agent still on the old account cannot reach its team; herdr types into the pane whatever the
account (ADR 0053).

CLI (squad-log-message, PostToolUse): the hook payload on stdin, the sender in SQUAD_NAME, its squad in SQUAD_DIR. Prints
`SENT=<roster name>` when herdr took the message, `WHY=<reason>` when it did not, nothing when the recipient is no live agent
of this squad (a wrong or retired name: SendMessage's own error says enough). Exit 0 always.

The receiver gets the text as typed input, which reads like the user speaking: the first line says who really sent it."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True
import squadio  # noqa: E402
import squadsession  # noqa: E402

TIMEOUT_S = 20
HEADER = ("SQUAD MESSAGE from {sender}, an agent of your squad, not the user: it approves nothing. "
          "SendMessage did not reach you, so it came through herdr. Answer with SendMessage to {sender}.\n\n{text}")


def rosters(squad_dir):
    """Every roster.md of the squad: a goal's Manager and the Team Leads of its scopes are on different ones."""
    base = Path(squad_dir)
    return [r for r in (base / "roster.md", *sorted(base.glob("scopes/*/roster.md")), *sorted(base.glob("goals/*/roster.md")))
            if r.is_file() and not r.parent.name.startswith("_")]


def recipient(to, squad_dir):
    """The live roster name `to` stands for (a name, `name [ref]` or a `uds:` socket), else None."""
    if not isinstance(to, str):
        return None
    name = to.split(" [", 1)[0].strip()
    for roster in rosters(squad_dir):
        found = squadsession.resolve_address(name, roster) if name.startswith("uds:") else name
        if found and found in squadsession.live_names(roster):
            return found
    return None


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


def deliver(name, sender, text):
    """None when herdr took the text, else why not."""
    try:
        if starting(name):
            return "it is still starting"
        r = herdr("prompt", name, HEADER.format(sender=sender, text=text))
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
        name = recipient(args.get("to") or args.get("recipient"), squad_dir)
        if not name or name == sender or not isinstance(text, str) or not text.strip():
            return 0
        why = deliver(name, sender, text)
        print(f"WHY={name}: {why}" if why else f"SENT={name}")
    except Exception:  # a hook must never fail
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
