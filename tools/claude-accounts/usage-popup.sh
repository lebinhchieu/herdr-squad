#!/usr/bin/env bash
# Herdr popup (prefix+u): both accounts' usage, fetched live from Anthropic's usage
# endpoint (what /usage shows) with each account's own login token. An expired token is
# renewed first, by Claude Code itself. Falls back to the status-line cache
# (record-usage.sh) when that fails or the request fails.
. "$HOME/.claude-accounts/lib.sh"
H="$HOME/.claude-accounts"
default=$(cat "$H/default" 2>/dev/null || echo 1)
python3 -I - "$H" "$default" "$(acct_dir 1)" "$(acct_dir 2)" "$(acct_dir 3)" <<'PY'
import json, os, shutil, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
home, default, *dirs = sys.argv[1:]
now = time.time()

def expired(cfg):
    try:
        c = json.load(open(f"{cfg}/.credentials.json"))["claudeAiOauth"]
        return c.get("expiresAt", 0) / 1000 < time.time()
    except (OSError, KeyError, ValueError):
        return False

def renew(cfg):
    """Claude Code renews its own token: headless /usage is a local command, no model call."""
    exe = shutil.which("claude")
    if not exe:
        return
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    if cfg != dirs[0]:  # account 1 must stay unset, see lib.sh
        env["CLAUDE_CONFIG_DIR"] = cfg
    try:
        p = subprocess.Popen([exe, "-p", "/usage", "--no-session-persistence", "--strict-mcp-config",
                              "--settings", '{"disableAllHooks":true}'], env=env, cwd=home,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return
    # The report itself takes ~25 s and is not needed: stop as soon as the token is renewed.
    end = time.time() + 45
    while p.poll() is None and time.time() < end and expired(cfg):
        time.sleep(0.5)
    if p.poll() is None:
        p.kill()
        p.wait()

def live(cfg):
    """(five_pct, five_reset_epoch, week_pct, week_reset_epoch), or a reason string."""
    try:
        c = json.load(open(f"{cfg}/.credentials.json"))["claudeAiOauth"]
    except (OSError, KeyError, ValueError):
        return "not logged in"
    # Never refresh with our own code: that could rotate the token out from under Claude Code's login.
    if c.get("expiresAt", 0) / 1000 < time.time():
        return "token expired - run it once to refresh"
    req = urllib.request.Request("https://api.anthropic.com/api/oauth/usage", headers={
        "Authorization": "Bearer " + c["accessToken"], "anthropic-beta": "oauth-2025-04-20"})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=8).read())
    except Exception as e:
        return f"request failed ({e})"
    ts = lambda s: datetime.fromisoformat(s).timestamp() if s else 0
    return (d["five_hour"]["utilization"], ts(d["five_hour"]["resets_at"]),
            d["seven_day"]["utilization"], ts(d["seven_day"]["resets_at"]))

def cached(a):
    try:
        f5, r5, f7, r7, at = open(f"{home}/usage-{a}").read().split()
        return (float(f5), float(r5), float(f7), float(r7)), float(at)
    except (OSError, ValueError):
        return None, None

def bar(p):
    n = max(0, min(10, round(p / 10)))
    return "#" * n + "." * (10 - n)

print("\n  Claude accounts\n")
stale = [d for d in dirs if expired(d)]
if stale:
    print("  renewing expired login...\n", flush=True)
    with ThreadPoolExecutor() as ex:
        list(ex.map(renew, stale))
for a, cfg in zip(("1", "2", "3"), dirs):
    tag = "  (default)" if a == default else ""
    u = live(cfg)
    if isinstance(u, tuple):
        note = "live"
    else:
        reason = u
        u, at = cached(a)
        note = f"{reason}; cached {int((now - at) // 60)}m ago" if u else reason
    print(f"  c{a}{tag}   {note}")
    if u:
        f5, r5, f7, r7 = u
        print(f"    5h  {bar(f5)} {f5:3.0f}%  resets {time.strftime('%H:%M', time.localtime(r5)) if r5 else '-'}")
        print(f"    7d  {bar(f7)} {f7:3.0f}%  resets {time.strftime('%a %H:%M', time.localtime(r7)) if r7 else '-'}")
    print()
PY
printf '  press any key to close'
read -rsn1
