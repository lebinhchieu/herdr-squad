"""Hold files of a home, the only reader of them: `switch.hold` (written by cautoswitch) and `sleep.hold` (the sleep pass).

Content: JSON {"until": <epoch s>, "names": [<agent>, ...], "owner": <optional: the writer's home>}. A hold is active while
`until` is above now. Missing, unreadable, not JSON, no number or past: not active, so a dead writer cannot block a team.
`names` are the agents that may not respawn yet.

CLI (squad-spawn): `squadhold.py <name> <home>...` exits 2 with the reason on stderr when a hold in one of the homes (empty
ones are skipped) refuses the spawn of <name>. With SQUAD_RESPAWN set only a hold that lists <name> refuses.
"""
import json
import os
import sys
import time
from pathlib import Path

import squadio

FILES = ("switch.hold", "sleep.hold")


def holds(home, now=None):
    """The active holds of one home: [{file, until, names, owner}]."""
    now = time.time() if now is None else now
    out = []
    for name in FILES:
        path = Path(home) / name
        try:
            o = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):  # RecursionError: very deeply nested JSON
            continue
        until = o.get("until") if isinstance(o, dict) else None
        if isinstance(until, bool) or not isinstance(until, (int, float)) or not until > now:
            continue
        names, owner = o.get("names"), o.get("owner")
        out.append({"file": path, "until": until, "names": [n for n in names if isinstance(n, str)] if isinstance(names, list) else [],
                    "owner": owner if isinstance(owner, str) else None})
    return out


def main(argv):
    squadio.utf8_stdio()
    name, *homes = argv
    active = [h for home in homes if home for h in holds(home)]
    if os.environ.get("SQUAD_RESPAWN"):
        active = [h for h in active if name in h["names"]]
    if not active:
        return 0
    print(f"account switch or sleep hold ({active[0]['file']}): spawn {name} after it ends", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
