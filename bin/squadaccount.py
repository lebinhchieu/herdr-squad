"""The Claude account an agent was asked to run on (ADR 0055). No request: nothing here applies, the pane follows its
herdr workspace as always.

  squadaccount.py check N                      can account N work now? Prints the reason; exit 0 yes, 1 no
  squadaccount.py ticket NN SCOPE_HOME REPO    the `Account:` line of ticket NN: 1, 2, 3 or nothing; exit 2 on a bad value
  squadaccount.py of-session SID [SECONDS]     the account a live session runs on (waits for it to appear), or nothing

The check is `caccount` of the account launchers (tools/claude-accounts). Without them no account can be asked for."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

ACCOUNTS = ("1", "2", "3")
CHECK_TIMEOUT_S = 90  # an expired login is refreshed first, which can take a minute


def check(acct):
    """-> (can it work, text)."""
    tool = shutil.which("caccount") or str(Path.home() / ".claude-accounts" / "bin" / "caccount")
    if not os.path.isfile(tool):
        return False, "caccount not found: run tools/claude-accounts/install.sh of the squad repo"
    try:
        r = subprocess.run([sys.executable, tool, acct], capture_output=True, encoding="utf-8", errors="replace",
                           timeout=CHECK_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"c{acct} could not be checked: {type(e).__name__}"
    return r.returncode == 0, (r.stdout.strip() or r.stderr.strip() or f"caccount exit {r.returncode}").splitlines()[-1]


def of_ticket(nn, scope, repo):
    """The account a ticket asks for, "" when it asks for none. ValueError on any other value."""
    import squadreviewpack
    import squadtaskprompt
    path, _ = squadreviewpack.find_ticket(scope, nn, repo or scope)
    texts = [p.read_text(encoding="utf-8", errors="replace") for p in [path, *squadreviewpack.find_drafts(scope, nn)]]
    val = next(filter(None, (squadtaskprompt.field(t, "Account", inline=True) for t in texts)), "")
    val = val.split("\u00b7")[0].strip().lower()
    if val in ("", "none", "default"):
        return ""
    m = re.fullmatch(r"c?([123])", val)
    if not m:
        raise ValueError(f"ticket {nn}: bad `Account:` value {val!r} (1, 2, 3 or default)")
    return m[1]


def of_session(sid, wait=0.0):
    """The account whose `sessions/` folder lists the live session, else None."""
    end = time.monotonic() + wait
    while True:
        for acct in ACCOUNTS:
            base = Path.home() / (".claude" if acct == "1" else f".claude-{acct}") / "sessions"
            for f in base.glob("*.json"):
                try:
                    if json.loads(f.read_text(encoding="utf-8", errors="replace")).get("sessionId") == sid:
                        return acct
                except (OSError, ValueError, AttributeError):
                    continue
        if time.monotonic() >= end:
            return None
        time.sleep(0.5)


def asked(home, name):
    """The account recorded for an agent in roles/<name>.overrides, else None."""
    try:
        m = re.search(r"^account=([123])\s*$", (Path(home) / "roles" / f"{name}.overrides").read_text(encoding="utf-8"), re.M)
    except OSError:
        return None
    return m[1] if m else None


def main(argv):
    import squadio
    squadio.utf8_stdio()
    cmd, args = argv[0] if argv else "", argv[1:]
    if cmd == "check" and len(args) == 1 and args[0] in ACCOUNTS:
        ok, text = check(args[0])
        print(text)
        return 0 if ok else 1
    if cmd == "ticket" and len(args) == 3:
        try:
            print(of_ticket(*args))
            return 0
        except Exception as e:
            print(f"squad-spawn: {e}", file=sys.stderr)
            return 2
    if cmd == "of-session" and len(args) in (1, 2):
        print(of_session(args[0], float(args[1]) if len(args) == 2 else 0.0) or "")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
