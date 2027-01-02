"""claude-accounts: cautoswitch, usage-popup.sh, record-usage.sh, on the shared harness tests/ca_stubs.py
(temp HOME, stub herdr/claude/pgrep, no network, every started process killed by pid in cleanup).

record-usage.sh input shape (verified against the live status line, ~/.claude/statusline-command.sh):
  record-usage.sh SESSION_ID FIVE_PCT FIVE_RESETS WEEK_PCT WEEK_RESETS
the four values come from the status-line JSON .rate_limits.{five_hour,seven_day}.{used_percentage,resets_at}.
REAL below is one line the live pipeline wrote (usage-1 of the live home). Before the first API reply of a
session the JSON has no rate_limits, so the four values are empty strings (the idle case); nothing is written.

Gap (no offline test possible): the live-fetch branch of usage-popup.sh and cautoswitch.usage(), which call
api.anthropic.com with a valid token. QA whitebox does one read-only live run of `echo x | usage-popup.sh`."""
import importlib.machinery
import importlib.util
import json
import os
import py_compile
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ca_stubs  # noqa: E402
import winlaunch  # noqa: E402
from ca_stubs import SRC, Env, bash_argv, requires_linux  # noqa: E402

REAL = ("10", "1792274400", "79", "1792461600")  # used %, reset epoch, used %, reset epoch

# stands in for the real cswitch (which detaches and drives herdr): records the call, writes the " done" line.
CSWITCH = """#!/usr/bin/env bash
echo "$1 $2" >> "$HOME/cswitch.calls"
echo "$(date -Is) $2 stub done" >> "$HOME/.claude-accounts/cswitch.log"
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.addCleanup(self.e.cleanup)
        self.H = self.e.acct
        self.e.env["TZ"] = "UTC"
        self.e.set_workspaces(("w1", 1, "one"), ("w2", 2, "two"))

    def usage_file(self, acct, five, week, age=0, r5="1792274400", r7="1792461600"):
        (self.H / f"usage-{acct}").write_text(f"{five} {r5} {week} {r7} {int(time.time()) - age}\n",
                                              encoding="utf-8")

    def write_creds(self, acct, expires_ms):
        """A fake login. A future expiry would make cautoswitch/popup call the real API: refused."""
        if expires_ms / 1000 > time.time():
            raise AssertionError("a test login must be expired: a valid token reaches the network")
        d = self.e.home / (".claude" if acct == "1" else f".claude-{acct}")
        d.mkdir(exist_ok=True)
        (d / ".credentials.json").write_text(
            json.dumps({"claudeAiOauth": {"accessToken": "fake", "expiresAt": expires_ms}}), encoding="utf-8")

    def log(self):
        p = self.H / "cswitch.log"
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def stub_cswitch(self):
        p = self.H / "bin" / "cswitch"
        p.unlink()
        p.write_text(CSWITCH, encoding="utf-8")
        p.chmod(0o755)

    def switch_calls(self):
        p = self.e.home / "cswitch.calls"
        return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


@requires_linux
class RecordUsageTest(Base):
    def rec(self, *args, **env):
        return winlaunch.run_script(self.H / "record-usage.sh", [*args], env={**self.e.env, **env},
                              capture_output=True, text=True, encoding="utf-8", timeout=20)

    def fields(self, acct="1"):
        return (self.H / f"usage-{acct}").read_text(encoding="utf-8").split()

    def test_account_1_without_config_dir(self):
        before = int(time.time())
        r = self.rec("sess-1", *REAL)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        five, r5, week, r7, at = self.fields()
        self.assertEqual((five, r5, week, r7), REAL)
        self.assertTrue(before <= int(at) <= int(time.time()))

    def test_account_from_config_dir_suffix(self):
        r = self.rec("s", *REAL, CLAUDE_CONFIG_DIR=str(self.e.home / ".claude-3"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.fields("3")[:4], list(REAL))
        self.assertFalse((self.H / "usage-1").exists())
        self.assertFalse((self.H / "usage-2").exists())

    def test_constant_usage_overwrites_one_line(self):
        self.rec("s", *REAL)
        self.rec("s", *REAL)
        self.assertEqual(len((self.H / "usage-1").read_text(encoding="utf-8").splitlines()), 1)
        self.rec("s", "11", "1792274400", "80", "1792461600")
        self.assertEqual(self.fields()[:4], ["11", "1792274400", "80", "1792461600"])

    def test_idle_status_line_writes_nothing_and_keeps_the_old_cache(self):
        self.rec("s", "", "", "", "")
        self.assertFalse((self.H / "usage-1").exists())
        self.rec("s", *REAL)
        old = (self.H / "usage-1").read_text(encoding="utf-8")
        self.rec("s", "", "", "", "")
        self.assertEqual((self.H / "usage-1").read_text(encoding="utf-8"), old)


@requires_linux
class PopupTest(Base):
    def popup(self):
        r = winlaunch.run_script(self.H / "usage-popup.sh", env=self.e.env, input="x", capture_output=True,
                           text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    @staticmethod
    def section(out, acct):
        parts = out.split(f"  c{acct}")
        assert len(parts) == 2, out
        return parts[1].split("\n\n")[0]

    def test_no_logins_no_cache_names_only_the_reason(self):
        out = self.popup()
        for a in "123":
            self.assertEqual(self.section(out, a).split("\n")[0].strip(), "not logged in" if a != "1"
                             else "(default)   not logged in")
        self.assertNotIn("5h", out)
        self.assertIn("press any key to close", out)

    def test_cache_shown_for_a_logged_out_account(self):
        self.usage_file(2, "40", "79", age=600)
        s = self.section(self.popup(), "2")
        self.assertIn("not logged in; cached 10m ago", s)
        self.assertIn("5h  ####......  40%", s)
        self.assertIn("7d  ########..  79%", s)
        r5 = datetime.fromtimestamp(1792274400, timezone.utc).strftime("%H:%M")
        r7 = datetime.fromtimestamp(1792461600, timezone.utc).strftime("%a %H:%M")
        self.assertIn(f"resets {r5}", s)
        self.assertIn(f"resets {r7}", s)

    def test_default_marker_follows_the_global_default_file(self):
        self.assertIn("c1  (default)", self.popup())
        self.e.default_file("2")
        out = self.popup()
        self.assertIn("c2  (default)", out)
        self.assertNotIn("c1  (default)", out)

    def test_expired_token_falls_back_to_the_cache(self):
        self.write_creds("2", int((time.time() - 3600) * 1000))
        self.usage_file(2, "68", "21", age=120, r5="0", r7="0")
        s = self.section(self.popup(), "2")
        # a renewal was asked of Claude Code, on that account only; the stub renews nothing
        calls = [json.loads(x) for x in (self.e.stub / "claude.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(c["argv"][:2], c["CLAUDE_CONFIG_DIR"]) for c in calls],
                         [(["-p", "/usage"], str(self.e.home / ".claude-2"))])
        self.assertIn("token expired - run it once to refresh; cached 2m ago", s)
        self.assertIn("68%", s)
        self.assertIn("resets -", s)  # an idle account has no reset time (0)

    def test_expired_token_and_no_cache_shows_only_the_reason(self):
        self.write_creds("3", int((time.time() - 3600) * 1000))
        s = self.section(self.popup(), "3")
        self.assertIn("token expired - run it once to refresh", s)
        self.assertNotIn("cached", s)
        self.assertNotIn("5h", s)

    def test_malformed_cache_is_ignored(self):
        (self.H / "usage-1").write_text("garbage\n", encoding="utf-8")
        s = self.section(self.popup(), "1")
        self.assertIn("not logged in", s)
        self.assertNotIn("5h", s)

    def test_bar_is_clamped_at_ten(self):
        self.usage_file(1, "150", "0", age=1)
        s = self.section(self.popup(), "1")
        self.assertIn("##########", s)
        self.assertNotIn("###########", s)


@requires_linux
class AutoswitchTest(Base):
    def pane(self, name, pane, ws, acct):
        """A stub claude of a squad pane (sleep mode, registered with the stub pgrep)."""
        extra = {"HERDR_WORKSPACE_ID": ws}
        if name:
            extra["SQUAD_NAME"] = name
        if acct != "1":
            extra["CLAUDE_CONFIG_DIR"] = str(self.e.home / f".claude-{acct}")
        return self.e.spawn_claude(pane, extra_env=extra)

    def auto(self, *args, herdr=True, env=None, timeout=90):
        e = dict(self.e.env, **(env or {}))
        if herdr:
            e["HERDR_ENV"] = "1"
        return winlaunch.run_script(self.H / "bin" / "cautoswitch", ["--once", *args], env=e, capture_output=True,
                              text=True, encoding="utf-8", timeout=timeout)

    def ws_default(self, ws):
        return (self.e.ws_file(ws) or "").strip() or None

    def module(self):
        """cautoswitch loaded in this process under the harness HOME/PATH (for pending() and two ticks)."""
        spec = importlib.util.spec_from_loader(
            "cautoswitch_t", importlib.machinery.SourceFileLoader("cautoswitch_t", str(SRC / "bin" / "cautoswitch")))
        mod = importlib.util.module_from_spec(spec)
        old, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the repo
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = old
        return mod

    def test_refuses_outside_herdr(self):
        r = self.auto(herdr=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not inside Herdr", r.stderr)

    def test_no_squad_panes(self):
        r = self.auto("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok: no squad panes", r.stdout)

    def test_only_registered_squad_claudes_are_found(self):
        # a process the stub pgrep does not list (a stand-in for the PO's live agents) never appears
        self.e.popen(["sleep", "100"], env={"SQUAD_NAME": "real-agent", "HERDR_PANE_ID": "p9",
                                            "HERDR_WORKSPACE_ID": "w1"})
        self.pane("", "p1", "w1", "1")  # no SQUAD_NAME
        d = self.e.tmp / "dd"
        d.mkdir()
        (d / "daemon").write_text("sleep 100\n", encoding="utf-8")
        daemon = self.e.popen(bash_argv("daemon", "run"), cwd=d, env={
            "SQUAD_NAME": "dev-d", "HERDR_PANE_ID": "p2", "HERDR_WORKSPACE_ID": "w1"})
        with open(self.e.stub / "pids", "a", encoding="utf-8") as f:
            f.write(f"{daemon.pid}\n")
        r = self.auto("--dry-run")
        self.assertIn("ok: no squad panes", r.stdout)
        self.assertNotIn("real-agent", r.stdout + self.log())

    def test_claude_missing_pane_or_workspace_id_is_skipped_without_error(self):
        for i, env in enumerate(({"SQUAD_NAME": "a", "HERDR_WORKSPACE_ID": "w1"},
                                 {"SQUAD_NAME": "b", "HERDR_PANE_ID": "p5"})):
            p = self.e.popen(["sleep", "100"], env=env)
            with open(self.e.stub / "pids", "a", encoding="utf-8") as f:
                f.write(f"{p.pid}\n")
        self.usage_file(1, 50, 20)
        self.pane("dev-1", "p1", "w1", "1")
        r = self.auto("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok: w1 -> c1 5h 50% 7d 20%", r.stdout)  # only the complete pane is found
        self.assertNotIn("w2", r.stdout)
        self.assertNotIn("error:", r.stdout + self.log())

    def test_cache_younger_than_900s_is_used(self):
        self.pane("dev-1", "p1", "w1", "1")
        self.usage_file(2, 20, 10)
        for age in (600, 880):  # 880, not 899: the run itself takes seconds on a slow disk
            self.usage_file(1, 95, 80, age=age)
            self.auto("--dry-run")
            self.assertEqual(self.log().count("would set w1 default to c2"), 1 if age == 600 else 2, age)

    def test_account_comes_from_config_dir_and_unset_means_1(self):
        self.usage_file(1, 95, 80)
        self.usage_file(2, 20, 10)
        self.usage_file(3, 20, 10)
        self.e.default_file("1")
        self.pane("dev-1", "p1", "w1", "1")
        self.pane("dev-2", "p2", "w1", "2")
        self.pane("dev-3", "p3", "w2", "3")
        r = self.auto("--dry-run")
        self.assertIn("w1 -> c1 5h 95% 7d 80%", r.stdout)
        self.assertIn("w2 -> c1 5h 95% 7d 80%", r.stdout)  # both workspaces fall back to the global default 1
        self.assertIn("would cswitch dev-2(p2) c2 -> c1", self.log())
        self.assertIn("would cswitch dev-3(p3) c3 -> c1", self.log())
        self.assertNotIn("dev-1(p1)", self.log())

    def test_below_threshold_stays(self):
        self.usage_file(1, 50, 20)
        self.pane("dev-1", "p1", "w1", "1")
        r = self.auto("--dry-run")
        self.assertIn("w1 -> c1 5h 50% 7d 20%", r.stdout)
        self.assertNotIn("would set", self.log())

    def test_bad_byte_in_child_output_is_replaced_not_a_traceback(self):
        # a child prints 0x90 (undefined in cp1252, invalid UTF-8): no traceback, the same decision as with clean output
        self.usage_file(1, 50, 20)
        self.pane("dev-1", "p1", "w1", "1")
        clean = self.auto("--dry-run")
        pgrep = self.e.stub / "bin" / "pgrep"
        script = pgrep.read_text(encoding="utf-8")
        extra = "printf '\\220\\n'\n"  # a line of one 0x90 byte, before the live pids
        pgrep.write_text(script.replace("for p in", extra + "for p in", 1), encoding="utf-8")
        bad = self.auto("--dry-run")
        self.assertEqual(bad.returncode, 0, bad.stderr)
        self.assertNotIn("Traceback", bad.stderr)
        self.assertIn("ok: w1 -> c1 5h 50% 7d 20%", clean.stdout)
        self.assertIn("ok: w1 -> c1 5h 50% 7d 20%", bad.stdout)

    def test_over_threshold_weekly_rank_wins_over_lower_5h(self):
        now = int(time.time())
        self.usage_file(1, 95, 80)
        self.usage_file(2, 30, 50, r7=str(now + 25 * 3600))  # 50% left in 25 h: 2.0/h
        self.usage_file(3, 20, 0, r7=str(now + 100 * 3600))  # 100% left in 100 h: 1.0/h, lower 5h
        self.pane("dev-1", "p1", "w1", "1")
        self.auto("--dry-run")
        self.assertRegex(self.log(), r"would set w1 default to c2 \(weekly rank, score 2\.0\d/h\): c1 5h 95% 7d 80%; c2 5h 30% 7d 50%")

    def test_over_threshold_falls_back_to_5h_order_when_weekly_top_is_busy(self):
        now = int(time.time())
        self.usage_file(1, 95, 80)
        self.usage_file(2, 70, 10, r7=str(now + 10 * 3600))  # weekly top, but 5h >= 60
        self.usage_file(3, 80, 10, r7=0)  # no reset time: step 4 only
        self.pane("dev-1", "p1", "w1", "1")
        self.auto("--dry-run")
        self.assertIn("would set w1 default to c2 (5h order): c1 5h 95% 7d 80%; c2 5h 70% 7d 10%", self.log())

    def test_at_threshold_counts_as_over(self):
        self.usage_file(1, 90, 80)
        self.usage_file(2, 20, 10)
        self.pane("dev-1", "p1", "w1", "1")
        self.auto("--dry-run")
        self.assertIn("would set w1 default to c2", self.log())

    def test_pick_next_rules(self):
        with mock.patch.dict(os.environ, self.e.env):
            pick = self.module().pick_next
        now, h = 1_000_000.0, 3600
        r = lambda hrs: now + hrs * h
        # step 1: 7d 95 is in the ranking, 95.1 is not; step 4 still takes the 95.1 account when 5h is the lowest
        self.assertEqual(pick(99, {"2": (10, 95, r(10)), "3": (5, 95.1, r(1))}, now)[0], "2")
        self.assertEqual(pick(99, {"3": (5, 95.1, r(1)), "2": (10, 100, r(1))}, now), ("3", "5h order"))
        # reset in the past counts as 1 h; unknown reset has no score
        self.assertEqual(pick(99, {"2": (10, 50, now - 5 * h), "3": (10, 0, None)}, now), ("2", "weekly rank, score 50.00/h"))
        self.assertEqual(pick(99, {"2": (40, 0, None), "3": (30, 90, None)}, now), ("3", "5h order"))
        # step 3 is 5h < 60 (59.9 yes, 60 no); step 4 works when every 5h is above 60
        self.assertEqual(pick(99, {"2": (59.9, 10, r(10))}, now)[0], "2")
        self.assertEqual(pick(99, {"2": (60, 10, r(10)), "3": (80, 10, r(1))}, now), ("2", "5h order"))
        # guard: the weekly top is not replaced by the 2nd in step 3; step 4 only takes a lower 5h; none lower: stay
        self.assertEqual(pick(50, {"2": (55, 0, r(1)), "3": (20, 50, r(10))}, now), ("3", "5h order"))
        self.assertIsNone(pick(50, {"2": (55, 0, r(1)), "3": (50, 10, r(1))}, now)[0])
        # step 4 skips locked accounts and accounts without usage
        self.assertIsNone(pick(99, {"2": (10, 100, r(1)), "3": None}, now)[0])
        # ties: lower 5h, then lower account number
        self.assertEqual(pick(99, {"3": (20, 50, r(10)), "2": (30, 50, r(10))}, now)[0], "3")
        self.assertEqual(pick(99, {"3": (20, 50, r(10)), "2": (20, 50, r(10))}, now)[0], "2")

    def test_an_agent_with_its_own_account_is_not_a_pane_to_switch(self):  # ADR 0055
        with mock.patch.dict(os.environ, self.e.env):
            m = self.module()
        base = {"HERDR_WORKSPACE_ID": "w1", "CLAUDE_CONFIG_DIR": m.CFG["2"]}
        m.claude_envs = lambda: [{**base, "SQUAD_NAME": "dev-1", "HERDR_PANE_ID": "p1", "SQUAD_ACCOUNT": "2"},
                                 {**base, "SQUAD_NAME": "dev-2", "HERDR_PANE_ID": "p2"}]
        self.assertEqual(m.squad_panes(), {"p2": ("dev-2", "2", "w1")})

    def test_caccount_says_why_an_account_cannot_work(self):  # ADR 0055
        with mock.patch.dict(os.environ, self.e.env):
            ca = self.module()
        loader = importlib.machinery.SourceFileLoader("caccount_t", str(SRC / "bin" / "caccount"))
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader("caccount_t", loader))
        with mock.patch.object(sys, "dont_write_bytecode", True):  # no __pycache__ in the repo
            loader.exec_module(m)
        self.assertEqual(m.check(ca, "2"), (False, "c2 cannot work: not logged in (run: c2 auth login)"))
        self.write_creds("2", 1000)
        at = "2030-01-01T00:00:00Z"
        for five, week, ok, want in ((10, 20, True, "ok: 5h 10%, week 20%"), (93, 20, True, "nearly full: 5h 93% (resets"),
                                     (100, 20, False, "cannot work: 5h 100% (resets"), (1, 100, False, "cannot work: 5h 1%, week 100% (resets")):
            ca.live_usage = lambda a: {"five_hour": {"utilization": five, "resets_at": at}, "seven_day": {"utilization": week, "resets_at": at}}
            got = m.check(ca, "2")
            self.assertEqual(got[0], ok, want)
            self.assertIn(want, got[1])
        ca.live_usage = lambda a: None
        self.assertIn("login has expired", m.check(ca, "2")[1])

    def test_usage_returns_week_reset_from_cache(self):
        self.usage_file(2, 10, 20, r7="1794300000")
        self.usage_file(3, 10, 20, r7="0")
        with mock.patch.dict(os.environ, self.e.env):
            m = self.module()
        self.assertEqual(m.usage("2"), (10.0, 20.0, 1794300000.0))
        self.assertEqual(m.usage("3"), (10.0, 20.0, None))
        self.assertIsNone(m.iso_epoch(None))
        self.assertEqual(m.iso_epoch("2026-11-10T00:00:00Z"), 1794268800.0)

    def test_over_threshold_stays_when_no_other_5h_is_lower(self):
        self.usage_file(1, 95, 10)
        self.usage_file(2, 96, 5)
        self.usage_file(3, 99, 5)
        self.pane("dev-1", "p1", "w1", "1")
        self.auto("--dry-run")
        self.assertIn("w1 c1 over 90% but no other account has a lower 5h and a 7d under 100%; staying", self.log())
        self.assertNotIn("would set", self.log())

    def test_threshold_option(self):
        self.usage_file(1, 60, 50)
        self.usage_file(2, 10, 10)
        self.pane("dev-1", "p1", "w1", "1")
        self.auto("--dry-run")
        self.assertNotIn("would set", self.log())
        self.auto("--dry-run", "--threshold", "50")
        self.assertIn("would set w1 default to c2", self.log())

    def test_usage_unavailable_stays(self):
        self.pane("dev-1", "p1", "w1", "1")
        r = self.auto("--dry-run")  # no cache at all
        self.assertIn("w1 -> c1 n/a", r.stdout)
        self.usage_file(1, 99, 99, age=901)  # stale
        self.usage_file(2, 1, 1)
        r = self.auto("--dry-run")
        self.assertIn("w1 -> c1 n/a", r.stdout)
        self.assertNotIn("would set", self.log())

    def test_workspace_default_comes_from_cdefault(self):
        self.usage_file(1, 95, 80)
        self.usage_file(2, 20, 10)
        self.usage_file(3, 20, 10)
        self.e.default_file("1")
        (self.H / "workspace-default").mkdir()
        (self.H / "workspace-default" / "w2").write_text("2\n", encoding="utf-8")
        self.pane("dev-1", "p1", "w1", "1")
        self.pane("dev-2", "p2", "w2", "2")
        r = self.auto("--dry-run")
        self.assertIn("w1 -> c1 5h 95% 7d 80%", r.stdout)  # global default
        self.assertIn("w2 -> c2 5h 20% 7d 10%", r.stdout)  # its own file
        self.assertIn("would set w1 default to c2", self.log())
        self.assertNotIn("would set w2", self.log())

    def test_dry_run_changes_nothing_and_logs_the_would_cswitch(self):
        self.usage_file(3, 10, 10)
        (self.H / "workspace-default").mkdir()
        (self.H / "workspace-default" / "w1").write_text("3\n", encoding="utf-8")
        self.stub_cswitch()
        self.pane("dev-1", "p1", "w1", "1")
        r = self.auto("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("[dry-run] would cswitch dev-1(p1) c1 -> c3", self.log())
        self.assertEqual(self.switch_calls(), [])
        self.assertEqual(self.ws_default("w1"), "3")
        self.assertEqual([c for c in self.e.herdr_calls() if c[:2] == ["workspace", "report-metadata"]], [])

    def test_recent_pending_switch_suppresses_the_retry(self):
        self.usage_file(3, 10, 10)
        (self.H / "workspace-default").mkdir()
        (self.H / "workspace-default" / "w1").write_text("3\n", encoding="utf-8")
        self.stub_cswitch()
        self.pane("dev-1", "p1", "w1", "1")
        recent = time.strftime("%Y-%m-%dT%H:%M:%S")
        (self.H / "cswitch.log").write_text(f"{recent} p1 dev-1 -> account 3: c3 --resume x\n", encoding="utf-8")
        self.auto()
        self.assertEqual(self.switch_calls(), [])

    def test_pending_ages_out_after_15_minutes(self):
        with mock.patch.dict(os.environ, self.e.env):
            mod = self.module()
            ts = lambda age: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - age))
            log = self.H / "cswitch.log"
            self.assertFalse(mod.pending("p1"))  # no log
            log.write_text(f"{ts(60)} p1 dev-1 -> account 3: c3\n", encoding="utf-8")
            self.assertTrue(mod.pending("p1"))
            self.assertFalse(mod.pending("p2"))  # another pane
            log.write_text(f"{ts(1000)} p1 dev-1 -> account 3: c3\n", encoding="utf-8")
            self.assertFalse(mod.pending("p1"))
            log.write_text(f"{ts(60)} p1 dev-1 -> account 3: c3\n{ts(30)} p1 dev-1 done\n", encoding="utf-8")
            self.assertFalse(mod.pending("p1"))  # the last line is the done line

    def test_expired_token_runs_one_refresh_then_uses_the_cache_and_does_not_retry(self):
        self.write_creds("1", int((time.time() - 3600) * 1000))
        self.usage_file(1, 50, 20)
        self.pane("dev-1", "p1", "w1", "1")
        env = dict(self.e.env, HERDR_ENV="1", HERDR_WORKSPACE_ID="w1")
        env.pop("CLAUDE_STUB_MODE", None)
        with mock.patch.dict(os.environ, env):
            mod = self.module()
            mod.tick(90, True)
            mod.tick(90, True)  # within 1800 s: no second refresh
        refresh = [c for c in self.e.claude_calls() if c["argv"][:1] == ["-p"]]
        self.assertEqual([c["argv"] for c in refresh],
                         [["-p", "ok", "--model", "haiku", "--no-session-persistence"]])
        self.assertEqual(refresh[0]["CLAUDE_CONFIG_DIR"], None)  # account 1
        self.assertIsNone(self.e.ws_file("w1"))  # ACCT_NO_WS_DEFAULT: the refresh is not a workspace default
        self.assertEqual(self.log().count("c1 token still expired after claude -p"), 1)

    def test_failed_refresh_is_retried_only_after_1800_seconds(self):
        self.write_creds("1", int((time.time() - 3600) * 1000))
        self.usage_file(1, 50, 20)
        self.pane("dev-1", "p1", "w1", "1")
        env = dict(self.e.env, HERDR_ENV="1", HERDR_WORKSPACE_ID="w1")
        env.pop("CLAUDE_STUB_MODE", None)
        refreshes = lambda: len([c for c in self.e.claude_calls() if c["argv"][:1] == ["-p"]])
        with mock.patch.dict(os.environ, env):
            mod = self.module()
            mod.tick(90, True)
            (acct,) = mod.REFRESH_FAILED
            mod.REFRESH_FAILED[acct] -= 1700  # failed 1700 s ago: still inside the limit
            mod.tick(90, True)
            self.assertEqual(refreshes(), 1)
            mod.REFRESH_FAILED[acct] -= 101  # now 1801 s ago: past it
            mod.tick(90, True)
            self.assertEqual(refreshes(), 2)

    def test_error_in_a_tick_is_logged_not_fatal(self):
        self.usage_file(1, 95, 80)
        self.usage_file(2, 20, 10)
        self.pane("dev-1", "p1", "w1", "1")
        p = self.H / "bin" / "cdefault"
        p.unlink()
        p.write_text("#!/usr/bin/env bash\n[ $# -gt 0 ] && exit 1\necho 1\n", encoding="utf-8")
        p.chmod(0o755)
        r = self.auto()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("autoswitch: error:", self.log())

    def test_full_chain_switches_the_workspace_default_then_the_pane(self):
        # the slow test (about 15 s): real cdefault and real cswitch against the stub herdr/claude
        pane = ca_stubs.PANE
        self.e.set_workspaces_real()  # the real capture: workspace w26
        self.e.set_pane()
        self.e.set_agents()
        self.usage_file(1, 95, 80)
        self.usage_file(2, 20, 10)
        self.usage_file(3, 90, 90)
        self.e.spawn_claude(pane, extra_env={"SQUAD_NAME": "plugin-tech-ca-repo", "HERDR_WORKSPACE_ID": "w26"})
        r = self.auto(env={"CLAUDE_STUB_MODE": "sleep"})  # the relaunched claude stays up
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.ws_default("w26"), "2")
        self.assertFalse((self.H / "default").exists())  # the global default is untouched
        self.assertIn("setting w26 default to c2", self.log())
        self.assertIn(["workspace", "report-metadata", "w26", "--source", "claude-accounts", "--token", "account=c2"],
                      [c[:7] for c in self.e.herdr_calls()])
        log = self.log()
        self.assertRegex(log, rf" {re.escape(pane)} plugin-tech-ca-repo -> account 2: ")
        self.assertRegex(log, re.compile(rf" {re.escape(pane)} plugin-tech-ca-repo done$", re.M))
        self.assertNotIn("FAILED", log)
        self.assertIn("retry: cswitch plugin-tech-ca-repo(" + pane + ") c1 -> c2", log)
        # AC1: the real cswitch started by cautoswitch waits 2 min, not the manual 10
        self.assertEqual([c for c in self.e.herdr_calls() if c[:2] == ["agent", "wait"]], [["agent", "wait", pane, "--until", "idle", "--until", "done", "--timeout", "120000"]])


class PairTest(unittest.TestCase):
    """Auto-switch is off in a workspace with an open pair scope (ADR 0043, amendment). Runs on every OS: herdr, the accounts
    and the panes are fakes."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.sq = Path(tmp.name) / "sq"
        loader = importlib.machinery.SourceFileLoader("cautoswitch_pair", str(SRC / "bin" / "cautoswitch"))
        self.m = m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cautoswitch_pair", loader))
        with mock.patch.object(sys, "dont_write_bytecode", True):
            loader.exec_module(m)
        self.default, self.bins, self.toasts, self.five = "3", [], [], 95
        m.H = tmp.name
        (Path(tmp.name) / "cswitch.log").write_text("", encoding="utf-8")
        m.SHORT_WAIT = 0
        m.squad_panes = self.panes
        m.workspace_default = lambda ws: self.default
        m.usage = lambda a: {"1": (5, 10, None), "2": (50, 10, None), "3": (self.five, 10, None)}[a]
        m.run_bin = self.run_bin
        m.notify = lambda title, body: self.toasts.append(body)
        m.team_on = lambda: False  # the resume path, as on Windows
        (self.sq / "goals" / "g1").mkdir(parents=True)

    def panes(self):
        self.m.SQUAD_ENV.update({"p1": (str(self.sq / "goals" / "g1"), "manager"), "p2": (str(self.sq / "scopes" / "team"), "dev")})
        return {"p1": ("mgr", "3", "w1"), "p2": ("dev", "3", "w1")}

    def run_bin(self, name, *args, **kw):
        self.bins.append((name, *args))
        if name == "cdefault":
            self.default = args[-1]

    def scope(self, name, mode, *events, goal="g1"):
        d = self.sq / "scopes" / name / "tasks"
        d.mkdir(parents=True, exist_ok=True)
        (d.parent / "scope.md").write_text(f"# {name}\n\ngoal: {goal}\n{mode}\n", encoding="utf-8")
        (d / "01.md").write_text("# T\n\nStatus: ready\n", encoding="utf-8")
        (self.sq / "task-events").mkdir(exist_ok=True)
        (self.sq / "task-events" / f"{name}.jsonl").write_text(
            "".join(json.dumps({"task": "01", "ev": e}) + "\n" for e in events), encoding="utf-8")

    def switched(self):
        return [b for b in self.bins if b[0] in ("cswitch", "cdefault")]

    def test_an_open_pair_keeps_the_workspace_and_asks_once_then_a_team_switches(self):
        self.scope("duo", "mode: pair", "claim")
        self.m.tick(90, False)
        self.m.tick(90, False)
        self.assertEqual(self.switched(), [])
        self.assertEqual(len(self.toasts), 1)
        self.assertIn("turn pair duo into a team", self.toasts[0])
        self.scope("duo", "", "claim")  # the Manager left the pair (SIZE-27)
        self.m.tick(90, False)
        self.assertEqual(self.switched(), [("cdefault", "--ws", "w1", "1"), ("cswitch", "1", "p1"), ("cswitch", "1", "p2")])

    def test_a_finished_pair_or_one_of_another_goal_does_not_turn_it_off(self):
        self.scope("old", "mode: pair", "claim", "handin", "pass", "decision")  # not closed yet: the folder is still there
        self.scope("other", "mode: pair", "claim", goal="g2")
        self.m.tick(90, False)
        self.assertIn(("cswitch", "1", "p1"), self.switched())
        self.assertEqual(self.toasts, [])


# stands in for the real cswitch like CSWITCH, but also writes the '-> account' line first, samples pending work
# the way the real detached block does (cwake --mark) and takes its outcome from mode.<pane> (done|failed|hang|skip).
# skip = the contract of cswitch (task 02): a busy pane makes the synchronous check print the skip line, log it, exit 75.
CSWITCH_W = """#!/usr/bin/env bash
echo "$1 $2" >> "$HOME/cswitch.calls"
echo "$2 ${CSWITCH_WAIT_MS:-unset}" >> "$HOME/cswitch.waits"
if [ "$(cat "$HOME/mode.$2" 2>/dev/null)" = skip ]; then
  echo "$(date -Is) $2 skipped: busy (blocked, -)" | tee -a "$HOME/.claude-accounts/cswitch.log"; exit 75
fi
if [ "$(cat "$HOME/mode.$2" 2>/dev/null)" = dialog ]; then
  echo "$(date -Is) $2 skipped: busy (blocked, -) at /exit" | tee -a "$HOME/.claude-accounts/cswitch.log"; exit 75
fi
echo "$(date -Is) $2 stub -> account $1: stub" >> "$HOME/.claude-accounts/cswitch.log"
[ "${CSWITCH_WAKE:-on}" = off ] || "$HOME/.claude-accounts/bin/cwake" --mark "$2" --clauses 13
case "$(cat "$HOME/mode.$2" 2>/dev/null || echo done)" in
  done)
    # the pane's claude restarts on the new account: same pane env, new CLAUDE_CONFIG_DIR
    for p in $(cat "$CA_STUB/pids" 2>/dev/null); do
      tr "\\0" "\\n" <"/proc/$p/environ" 2>/dev/null | grep -qx "HERDR_PANE_ID=$2" || continue
      env=$(tr "\\0" "\\n" <"/proc/$p/environ" 2>/dev/null | grep -E "^(SQUAD_NAME|HERDR_WORKSPACE_ID|SCOPE_DIR)=")
      kill "$p"
      # wait for a state that stays: the old claude is gone (or a zombie); the failure names the state
      for _ in $(seq 100); do st=$(cat "/proc/$p/stat" 2>/dev/null) || break; case "${st##*) }" in Z*) break ;; esac; sleep 0.05; done
      st=$(cat "/proc/$p/stat" 2>/dev/null); case "$st" in ""|*") Z"*) ;; *) echo "$(date -Is) $2 stub FAILED: old claude $p still alive" >> "$HOME/.claude-accounts/cswitch.log" ;; esac
      n=$(wc -w < "$CA_STUB/pids")
      cfg="$HOME/.claude-$1"; [ "$1" = 1 ] && cfg=""
      ( export $env HERDR_PANE_ID="$2" HERDR_ENV=1 CLAUDE_STUB_MODE=sleep; [ -n "$cfg" ] && export CLAUDE_CONFIG_DIR="$cfg"
        nohup "$CA_STUB/bin/claude" >/dev/null 2>&1 </dev/null & )
      # wait for a state that stays: the new claude registered its pid
      for _ in $(seq 100); do [ "$(wc -w < "$CA_STUB/pids")" -gt "$n" ] && break; sleep 0.05; done
      [ "$(wc -w < "$CA_STUB/pids")" -gt "$n" ] || echo "$(date -Is) $2 stub FAILED: new claude never registered (pids: $(wc -w < "$CA_STUB/pids"), expected over $n)" >> "$HOME/.claude-accounts/cswitch.log"
      break
    done
    echo "$(date -Is) $2 stub done" >> "$HOME/.claude-accounts/cswitch.log" ;;
  failed) echo "$(date -Is) $2 FAILED: claude did not restart" >> "$HOME/.claude-accounts/cswitch.log" ;;
esac
"""


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def asst(t, stop, content=None):
    m = {"stop_reason": stop}
    if content is not None:
        m["content"] = content
    return {"type": "assistant", "timestamp": iso(t), "message": m}


def user(t, content=None):
    m = {"stop_reason": None}
    if content is not None:
        m["content"] = content
    return {"type": "user", "timestamp": iso(t), "message": m}


def send(t, call_id, to, error=None):
    """A SendMessage call and its result (error: None = no result yet, True = failed, False = sent)."""
    out = [asst(t, "tool_use", [{"type": "tool_use", "name": "SendMessage", "id": call_id,
                                 "input": {"to": to, "summary": "STATUS 02", "message": "STATUS 02: x"}}])]
    if error is not None:
        # real shape: no is_error; record-level toolUseResult.success and a JSON text content
        body = {"success": True, "message": "sent"} if not error else {"success": False, "message": "No agent named x is reachable."}
        rec = user(t + 1, [{"type": "tool_result", "tool_use_id": call_id,
                            "content": [{"type": "text", "text": json.dumps(body)}]}])
        rec["toolUseResult"] = body
        out.append(rec)
    return out


NOW = time.time()
IDLE = [asst(NOW - 600, "end_turn")]
CUT_OFF = [asst(NOW - 600, "end_turn"), user(NOW - 300), asst(NOW - 290, "tool_use")]


@requires_linux
class WakeTest(Base):
    """Pending-work wake (design: tasks/01.md ## Design): every off-default pane moves, only a pane with pending
    work gets one wake prompt, after its workspace batch is back."""

    auto = AutoswitchTest.auto
    module = AutoswitchTest.module
    ws_default = AutoswitchTest.ws_default

    def setUp(self):
        super().setUp()
        self.e.env["CWAKE_TIMEOUT_MS"] = "300"
        self.e.env["CSWITCH_WAKE_GAP"] = "0"
        (self.H / "workspace-default").mkdir()
        (self.H / "workspace-default" / "w1").write_text("3\n", encoding="utf-8")  # target c3; panes run c2
        self.stub_cswitch_w()
        self.rows = []
        self.scope = self.e.tmp / "scope"
        self.scope.mkdir()
        # the wake tests move panes with cswitch; roster() turns the team move on
        self.e.env["CSWITCH_RESPAWN"] = "off"

    def stub_cswitch_w(self):
        p = self.H / "bin" / "cswitch"
        p.unlink()
        p.write_text(CSWITCH_W, encoding="utf-8")
        p.chmod(0o755)

    def squad(self, name, pane, recs=IDLE, status="idle", ws="w1", acct="2", sid=None, role=None):
        sid = sid or f"sid-{name}"
        extra = {"HERDR_WORKSPACE_ID": ws, "SQUAD_NAME": name, "SCOPE_DIR": str(self.scope)}
        if acct != "1":
            extra["CLAUDE_CONFIG_DIR"] = str(self.e.home / f".claude-{acct}")
        if role:
            extra["SQUAD_ROLE"] = role
        proc = self.e.spawn_claude(pane, extra_env=extra)
        self.rows.append((pane, name, ws, sid, status))
        self.e.set_agent_rows(*self.rows)
        if recs is not None:
            self.e.set_transcript(sid, recs)
        return proc

    def mode(self, pane, value):
        (self.e.home / f"mode.{pane}").write_text(value, encoding="utf-8")

    def tick(self, n=1, fake_clock=None, mod=None, dry=False):
        """cautoswitch.tick in this process (HOME/PATH of the harness), sleeps shortened. Pass the module a
        former call returned to keep its in-memory state (tick number, backoff). self.slept = seconds "slept"."""
        env = dict(self.e.env, HERDR_ENV="1")
        real_sleep = time.sleep
        with mock.patch.dict(os.environ, env):
            mod = mod or self.module()
            clock = self.slept = [0]
            fast = lambda s: (clock.__setitem__(0, clock[0] + s), real_sleep(0.02))
            patches = [mock.patch("time.sleep", fast)]
            if fake_clock:
                real_time = time.time
                patches.append(mock.patch("time.time", lambda: real_time() + clock[0]))
            for pt in patches:
                pt.start()
            try:
                for _ in range(n):
                    mod.tick(90, dry)
            finally:
                for pt in patches:
                    pt.stop()
        return mod

    def prompts(self):
        """Wake prompts (every `agent prompt` that is not /exit): [(pane, text)]."""
        return [(c[2], c[3]) for c in self.e.herdr_calls() if c[:2] == ["agent", "prompt"] and c[3] != "/exit"]

    def marker(self, pane):
        p = self.H / "wake-pending" / pane
        return p.read_text(encoding="utf-8").split(None, 2) if p.exists() else None

    # the team move: squad panes save notes and hold, then respawn (a roster row) or are resumed, together

    def roster(self, *names):
        self.e.env.pop("CSWITCH_RESPAWN", None)
        rows = "".join(f"| {n} | dev |\n" for n in names)
        (self.scope / "roster.md").write_text("| Agent | Role |\n| --- | --- |\n" + rows, encoding="utf-8")

    def notes(self, mod, name):
        """The agent saves its notes after the hold ask."""
        asked = mod.MOVES["w1"]["members"][name]["asked"]
        p = self.scope / "roles" / f"{name}.notes.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text("notes\n", encoding="utf-8")
        os.utime(p, (asked + 1, asked + 1))

    def hold(self):
        p = self.scope / "switch.hold"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def asks(self):
        """Prompts of the move (hold asks and goes): [(pane, text)]."""
        return [(p, t) for p, t in self.prompts() if t.startswith("ACCOUNT SWITCH")]

    def toasts(self):
        return [c for c in self.e.herdr_calls() if c[:2] == ["notification", "show"]]

    def test_team_holds_until_all_are_ready_then_goes_in_two_waves(self):
        self.roster("dev-a", "dev-b")
        self.squad("dev-a", "p1", status="idle")
        self.squad("dev-b", "p2", status="working")
        mod = self.tick()
        got = dict(self.asks())
        self.assertEqual([p for p, _ in self.asks()], ["p1", "p2"])
        self.assertIn("save notes now, then hold", got["p1"])
        self.assertIn("the team is waiting for you: finish the current step, then save notes and hold", got["p2"])
        for pane, name in (("p1", "dev-a"), ("p2", "dev-b")):
            for part in ("from account c2 to c3", "If you already run on c3", "The team waits for: dev-b.",
                         f"{self.scope}/roles/{name}.notes.md", "wait for the go"):
                self.assertIn(part, got[pane])
            self.assertNotIn("squad-respawn", got[pane])
        first = self.hold()
        self.assertEqual(first["names"], ["dev-a", "dev-b"])
        self.assertAlmostEqual(first["until"], time.time() + 900, delta=60)
        self.assertEqual(mod.pause(300), 60)
        self.notes(mod, "dev-a")
        self.tick(mod=mod)  # dev-b still works: no go, no cswitch
        self.assertEqual((len(self.asks()), self.switch_calls()), (2, []))
        self.assertGreater(self.hold()["until"], first["until"])
        self.notes(mod, "dev-b")
        self.e.set_status("p2", "idle")
        self.tick(2, mod=mod)  # wave 1: the one that was idle; wave 2 waits for it to move
        self.assertEqual([p for p, _ in self.asks()], ["p1", "p2", "p1"])
        go = self.asks()[-1][1]
        for part in ("ACCOUNT SWITCH: go", "`squad-respawn dev-a`", "`squad-respawn dev-a --lazy`", "10 minute timeout"):
            self.assertIn(part, go)
        self.assertEqual(self.hold()["names"], ["dev-b"])
        # the reader of the hold lets squad-respawn through for the member given the go, and nobody else yet
        spawn = lambda n: subprocess.run([sys.executable, str(SRC.parents[1] / "bin" / "squadhold.py"), n, str(self.scope)],
                                         env=dict(self.e.env, SQUAD_RESPAWN="1"), capture_output=True).returncode
        self.assertEqual((spawn("dev-a"), spawn("dev-b")), (0, 2))
        self.squad("dev-a", "p9", acct="3", sid="sid-new-a")
        self.tick(mod=mod)
        self.assertIn("respawned: dev-a now on pane p9", self.log())
        self.assertEqual([p for p, _ in self.asks()][3:], ["p2"])
        self.assertEqual(self.hold()["names"], [])  # still held: dev-b has not moved yet
        self.squad("dev-b", "p8", acct="3", sid="sid-new-b")
        self.tick(mod=mod)
        self.assertIsNone(self.hold())
        self.assertEqual((self.switch_calls(), mod.pause(300)), ([], 300))

    def test_asked_agent_respawns_and_the_batch_is_woken_after_it(self):
        self.roster("dev-a", "dev-b")
        old = self.squad("dev-a", "p1", CUT_OFF, status="working")
        self.squad("dev-b", "p2", IDLE, acct="3")
        mod = self.tick()
        self.assertEqual([p for p, _ in self.prompts()], ["p1"])
        self.e.set_transcript("sid-dev-b", send(time.time() + 2, "t1", "dev-a", error=True))
        self.tick(mod=mod)  # still open: not asked again, nobody woken
        self.assertEqual(len(self.prompts()), 1)
        self.notes(mod, "dev-a")
        self.e.set_status("p1", "idle")
        self.tick(mod=mod)
        self.squad("dev-a", "p9", IDLE, acct="3", sid="sid-new")
        self.tick(mod=mod)  # the old pane is still listed
        self.assertIn("respawned: dev-a now on pane p9", self.log())
        self.assertEqual([p for p, _ in self.prompts()], ["p1", "p1", "p2"])
        self.assertEqual(self.switch_calls(), [])
        self.assertEqual(mod.pause(300), 300)
        # a failed respawn leaves only the old pane: it is moved, not left pinned
        pids = self.e.stub / "pids"
        for pid in pids.read_text(encoding="utf-8").split()[-1:]:
            os.kill(int(pid), signal.SIGKILL)
        self.tick(mod=mod)
        self.assertEqual(self.switch_calls(), ["3 p1"])
        old.kill()
        old.wait()

    def test_a_blocked_member_is_waited_for_and_asked_when_it_clears(self):
        self.roster("dev-a", "dev-b", "dev-c")
        self.squad("dev-a", "p1", status="blocked")
        self.squad("dev-b", "p2")
        self.e.set_bg("p2")
        self.squad("dev-c", "p3")
        mod = self.tick()
        self.assertEqual([p for p, _ in self.asks()], ["p2", "p3"])  # never a prompt into a dialog
        self.assertIn("finish the current step", dict(self.asks())["p2"])  # background work counts as working
        self.assertIn("The team waits for: dev-a, dev-b.", dict(self.asks())["p3"])
        self.e.set_bg("p2", None)
        self.notes(mod, "dev-b")
        self.notes(mod, "dev-c")
        self.e.env["CSWITCH_NOTES_WAIT"] = "0"
        self.tick(3, mod=mod)
        self.assertEqual((len(self.asks()), self.switch_calls()), (2, []))
        self.assertEqual(len(self.toasts()), 1)
        self.assertIn("dev-a(p1) is blocked", self.log())
        self.e.set_status("p1", "idle")
        self.tick(mod=mod)
        self.assertEqual([p for p, _ in self.asks()], ["p2", "p3", "p1"])

    def test_unasked_agents_are_resumed_and_a_dry_run_asks_nobody(self):
        self.roster("dev-a", "coach", "coach-old")
        self.squad("dev-a", "p1")
        self.squad("coach", "p2", role="process-coach")
        self.squad("coach-old", "p4", role="token-coach")
        self.squad("stranger", "p3")  # no roster row
        self.tick(dry=True)
        self.assertIn("[dry-run] would ask dev-a(p1) to save notes and hold, c2 -> c3", self.log())
        self.assertIn("[dry-run] would ask coach(p2)", self.log())
        self.assertEqual((self.prompts(), self.switch_calls(), self.hold()), ([], [], None))
        self.e.env["CSWITCH_RESPAWN"] = "off"
        self.tick()
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2", "3 p3", "3 p4"])  # `off`: dev-a is resumed too
        self.assertEqual((self.prompts(), self.hold()), ([], None))

    def test_coach_and_an_agent_without_notes_are_resumed_at_the_go(self):
        self.roster("dev-a", "coach")
        self.squad("coach", "p1", role="process-coach")
        self.squad("dev-a", "p2")
        mod = self.tick()
        self.assertEqual([p for p, _ in self.asks()], ["p1", "p2"])
        self.notes(mod, "coach")
        self.tick(mod=mod)
        self.assertEqual(self.switch_calls(), [])  # dev-a is idle without notes, inside the wait
        mod.MOVES["w1"]["members"]["dev-a"]["idle_at"] = time.time() - 700
        self.tick(mod=mod)
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        self.assertEqual(len(self.asks()), 2)  # no go prompt to either
        self.assertEqual((self.hold()["names"], mod.pause(300)), ([], 60))  # held until both are on c3
        self.tick(2, mod=mod)  # the stub cswitch relaunched both on c3: one release each
        self.assertEqual([p for p, _ in self.asks()][2:], ["p1", "p2"])
        for _, text in self.asks()[2:]:
            self.assertIn("ACCOUNT SWITCH: go. You are on account c3: carry on with what you held", text)
        self.assertNotIn("squad-respawn", " ".join(t for _, t in self.asks()))
        self.assertEqual((self.hold(), mod.pause(300)), (None, 300))

    def test_a_member_dropped_by_a_flip_back_is_released_once_and_never_into_a_dialog(self):
        self.roster("dev-a", "dev-b")
        self.squad("dev-a", "p1")
        self.squad("dev-b", "p2", status="blocked")
        mod = self.tick()
        self.e.set_status("p1", "blocked")
        (self.H / "workspace-default" / "w1").write_text("2\n", encoding="utf-8")
        self.tick(mod=mod)
        self.assertEqual((len(self.asks()), self.hold()), (1, None))
        self.e.set_status("p1", "idle")
        self.tick(2, mod=mod)
        self.assertEqual([p for p, _ in self.asks()], ["p1", "p1"])  # dev-b was never told to hold
        self.assertIn("You are on account c2", self.asks()[-1][1])

    def test_a_default_that_changes_after_a_go_leaves_that_member_to_respawn(self):
        self.roster("dev-a", "dev-b")
        old = self.squad("dev-a", "p1")
        self.squad("dev-b", "p2", status="working")
        mod = self.tick()
        self.notes(mod, "dev-a")
        self.notes(mod, "dev-b")
        self.e.set_status("p2", "idle")
        self.tick(mod=mod)  # go to dev-a, which was idle; dev-b's turn comes after
        for n in ("dev-a", "dev-b"):
            (self.scope / "roles" / f"{n}.notes.md").unlink()
        (self.H / "workspace-default" / "w1").write_text("1\n", encoding="utf-8")
        self.tick(mod=mod)
        self.assertEqual(self.hold()["names"], ["dev-b"])  # dev-a stays out: its squad-respawn may still run
        old.kill()
        old.wait()
        self.squad("dev-a", "p9", acct="3", sid="sid-new-a")  # it followed the old go
        self.tick(mod=mod)
        self.assertEqual(self.hold()["names"], ["dev-a", "dev-b"])
        self.assertEqual([p for p, _ in self.asks()], ["p1", "p2", "p1", "p2", "p9"])
        self.assertEqual(self.switch_calls(), [])

    def test_once_starts_no_team_move(self):
        self.roster("dev-a")
        self.squad("dev-a", "p1")
        self.auto()
        self.assertEqual((self.asks(), self.hold(), self.switch_calls()), ([], None, []))
        self.assertIn("not moved: dev-a(p1); --once starts no team move", self.log())

    def test_ask_timeout_resumes_a_pane_that_stopped_working_and_never_asks_twice(self):
        self.roster("dev-a")
        self.squad("dev-a", "p1")
        self.mode("p1", "skip")
        mod = self.tick()
        self.notes(mod, "dev-a")
        self.tick(mod=mod)  # go
        self.e.set_status("p1", "working")
        self.e.env["CSWITCH_NOTES_WAIT"] = "0"
        self.tick(mod=mod)  # timed out but still working: keep waiting
        self.assertEqual(self.switch_calls(), [])
        self.e.set_status("p1", "blocked")  # as the stub's skip line says: only the backoff retries
        self.tick(4, mod=mod)  # resumed, skipped, backed off, resumed again
        self.assertEqual(self.switch_calls(), ["3 p1", "3 p1"])
        self.assertEqual(len(self.asks()), 2)

    def test_a_full_account_is_resumed_at_once_with_no_hold(self):
        self.roster("dev-a", "dev-b")
        self.squad("dev-a", "p1", status="working")
        mod = self.tick()
        self.assertEqual(self.hold()["names"], ["dev-a"])
        self.usage_file("2", 100, 50)
        self.squad("dev-b", "p2")  # full before it was asked
        self.tick(mod=mod)
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        self.assertIsNone(self.hold())
        self.assertEqual([p for p, _ in self.asks()], ["p1"])

    def test_respawn_that_lands_off_default_is_resumed_with_a_hint(self):
        self.roster("dev-a")
        old = self.squad("dev-a", "p1")
        mod = self.tick()
        self.notes(mod, "dev-a")
        self.tick(mod=mod)
        old.kill()
        old.wait()
        self.squad("dev-a", "p9", sid="sid-new")  # still c2: the shell rc line is missing
        self.tick(mod=mod)
        self.assertEqual(self.switch_calls(), ["3 p9"])
        self.assertIn("Check that your shell rc sets CLAUDE_CONFIG_DIR from cdefault", self.log())
        self.assertEqual(len(self.asks()), 2)
        self.assertIsNone(self.hold())

    def test_cut_off_pane_is_woken_once_and_an_idle_pane_is_only_moved(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-b", "p2", IDLE, status="working")  # mid-turn at tick start; idle again when sampled
        self.tick(2)
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        got = self.prompts()
        self.assertEqual([p for p, _ in got], ["p1"])
        self.assertIn("Your Claude account changed (2 -> 3)", got[0][1])
        self.assertIn("answer with one line", got[0][1])
        self.assertRegex(self.log(), r" p1 dev-a wake sent$")
        self.assertIsNone(self.marker("p1"))  # one tick moved them; the second must not re-wake
        self.assertNotIn(" p2 dev-b wake", self.log())
        self.assertEqual(len(self.prompts()), 1)

    def test_blocked_at_sample_time_marks_and_a_later_idle_wakes(self):
        self.squad("dev-a", "p1", IDLE, status="blocked")
        self.e.set_status("p1", "blocked")
        r = winlaunch.run_script(self.H / "bin" / "cwake", ["--mark", "p1", "--clauses", "13"],
                           env=dict(self.e.env), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x.strip() for x in self.marker("p1")[1:]], ["dev-a", "blocked"])
        self.e.set_status("p1", "idle")
        self.tick()
        self.assertEqual([p for p, _ in self.prompts()], ["p1"])

    def test_unanswered_message_marks_the_pane(self):
        self.squad("dev-a", "p1", IDLE)
        (self.scope / "messages.jsonl").write_text(
            json.dumps({"ts": iso(NOW - 100), "from": "x", "to": "dev-a", "type": "ASK", "task": "02"}) + "\n"
            + json.dumps({"ts": iso(NOW - 100), "from": "x", "to": "other", "type": "ASK", "task": "02"}) + "\n",
            encoding="utf-8")
        self.tick()
        self.assertEqual([p for p, _ in self.prompts()], ["p1"])

    def test_message_older_than_the_last_turn_is_not_pending(self):
        self.squad("dev-a", "p1", IDLE)
        (self.scope / "messages.jsonl").write_text(
            json.dumps({"ts": iso(NOW - 900), "from": "x", "to": "dev-a"}) + "\n", encoding="utf-8")
        self.tick()
        self.assertEqual(self.prompts(), [])

    def test_failed_send_sender_is_woken_only_after_the_last_pane_is_back(self):
        # failure timestamp after T0 (the '-> account' line written during the tick): a future time in the fixture
        self.squad("dev-a", "p1", IDLE + send(NOW + 600, "t1", "dev-b", error=True) + [asst(NOW + 610, "end_turn")])
        self.squad("dev-b", "p2", IDLE)
        self.tick()
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        self.assertEqual([p for p, _ in self.prompts()], ["p1"])
        lines = self.log().splitlines()
        done2 = max(i for i, l in enumerate(lines) if " p2 stub done" in l)
        sent = next(i for i, l in enumerate(lines) if " p1 dev-a wake sent" in l)
        self.assertLess(done2, sent)
        self.tick()
        self.assertEqual(len(self.prompts()), 1)  # a later tick does not re-wake the woken sender

    def test_failed_send_before_the_batch_or_followed_by_a_success_is_not_pending(self):
        self.squad("dev-a", "p1", IDLE + send(NOW - 5000, "t1", "dev-b", error=True) + [asst(NOW - 4990, "end_turn")])
        self.squad("dev-c", "p3", IDLE + send(NOW + 600, "t2", "dev-b", error=True)
                   + send(NOW + 620, "t3", "dev-b", error=False) + [asst(NOW + 640, "end_turn")])
        self.tick()
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p3"])
        self.assertEqual(self.prompts(), [])

    def test_pane_not_idle_in_the_gate_gets_no_prompt_and_a_skip_line(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.e.set_status("p1", "working")
        self.tick()
        self.assertEqual(self.switch_calls(), ["3 p1"])  # still moved
        self.assertEqual(self.prompts(), [])
        self.assertIn("WAKE SKIPPED p1 state=working", self.log())
        self.assertRegex(self.log(), r" p1 dev-a wake skipped$")
        self.assertIsNone(self.marker("p1"))  # no retry loop
        self.tick()
        self.assertEqual(self.prompts(), [])

    def test_pane_without_squad_name_is_neither_moved_nor_woken(self):
        self.e.spawn_claude("p9", extra_env={"HERDR_WORKSPACE_ID": "w1", "CLAUDE_CONFIG_DIR": str(self.e.home / ".claude-2")})
        self.squad("dev-a", "p1", IDLE)
        self.tick()
        self.assertEqual(self.switch_calls(), ["3 p1"])
        self.assertEqual(self.prompts(), [])
        self.assertNotRegex(self.log(), r"\bp9\b")  # a word: the random tmp dir name can contain "p9"

    def test_wake_off_moves_everything_and_samples_and_sends_nothing(self):
        self.e.env["CSWITCH_WAKE"] = "off"
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-b", "p2", CUT_OFF)
        self.tick()
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        self.assertEqual(self.prompts(), [])
        self.assertFalse((self.H / "wake-pending").exists())
        self.assertNotIn("wake", self.log().replace("autoswitch:", ""))

    def test_failed_move_keeps_its_marker_while_the_others_are_woken_and_a_retry_wakes_it(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-b", "p2", CUT_OFF)
        self.squad("dev-c", "p3", CUT_OFF)
        self.mode("p3", "failed")
        self.tick()
        self.assertEqual(sorted(p for p, _ in self.prompts()), ["p1", "p2"])  # C does not hold them up
        self.assertIsNotNone(self.marker("p3"))
        # retry fails again: still no wake, marker kept
        self.tick()
        self.assertEqual(len(self.prompts()), 2)
        self.assertIsNotNone(self.marker("p3"))
        self.assertEqual(self.switch_calls().count("3 p3"), 2)
        # retry succeeds: C is woken, A and B are not woken again
        self.mode("p3", "done")
        self.tick()
        self.assertEqual(sorted(p for p, _ in self.prompts()), ["p1", "p2", "p3"])
        self.assertIsNone(self.marker("p3"))
        self.assertEqual(self.switch_calls().count("3 p1"), 1)

    def test_a_move_still_running_after_the_short_wait_holds_the_workspace_wake_but_not_the_loop(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-c", "p3", CUT_OFF)
        self.mode("p3", "hang")  # neither done nor FAILED: still pending after SHORT_WAIT
        self.tick(fake_clock=True)
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p3"])  # p1 was moved; p3 waited one SHORT_WAIT
        self.assertEqual(self.prompts(), [])  # the wake waits for the whole workspace (next tick)
        self.assertIsNotNone(self.marker("p1"))
        self.assertIsNotNone(self.marker("p3"))

    def test_a_cswitch_still_in_its_15_minutes_delays_the_workspace_wake_to_the_next_tick(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-c", "p3", IDLE)
        recent = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 60))
        (self.H / "cswitch.log").write_text(f"{recent} p3 dev-c -> account 3: c3 --resume x\n", encoding="utf-8")
        self.tick()
        self.assertEqual(self.switch_calls(), ["3 p1"])  # p3 is skipped by pending()
        self.assertEqual(self.prompts(), [])
        self.assertIsNotNone(self.marker("p1"))

    def test_a_stuck_pane_costs_one_short_wait_and_the_normal_pane_switches_in_the_same_tick(self):
        self.squad("dev-a", "p1", IDLE)
        self.squad("dev-b", "p2", IDLE)
        self.mode("p1", "hang")  # '-> account' line, no result
        mod = self.tick(fake_clock=True)
        self.assertEqual(sorted(self.switch_calls()), ["3 p1", "3 p2"])
        self.assertEqual(mod.SHORT_WAIT, 60)
        self.assertLess(self.slept[0], 70)  # one wait of 60 s, not 900
        self.assertRegex(self.log(), re.compile(r" p2 stub done$", re.M))
        self.assertTrue(mod.pending("p1"))  # still pending: not switched twice
        self.tick(mod=mod, fake_clock=True)
        self.assertEqual(self.switch_calls().count("3 p1"), 1)
        # the watcher's timeout skip arrives after the window: the next tick turns it into a backoff, no retry
        self.e.set_status("p1", "working")
        with open(self.H / "cswitch.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} p1 skipped: busy (working, -)\n")
        self.tick(mod=mod, fake_clock=True)
        self.assertEqual(self.switch_calls().count("3 p1"), 1)
        self.assertIn("backoff: dev-a(p1) skipped: busy (working, -); miss 1, next try in 2 ticks (tick 5)", self.log())

    def waits(self):
        p = self.e.home / "cswitch.waits"
        return p.read_text(encoding="utf-8").splitlines() if p.exists() else []

    def test_pane_that_stays_working_is_skipped_after_the_short_wait_and_frees_its_slot(self):
        for i in (1, 2, 3):
            self.squad(f"dev-{i}", f"p{i}", IDLE)
        self.mode("p1", "hang")  # '-> account' line, no result: stays working
        self.mode("p2", "hang")
        mod = self.tick(fake_clock=True)
        self.assertEqual(self.waits(), ["p1 120000", "p2 120000"])  # AC1: cautoswitch passes SWITCH_WAIT_MS
        self.assertEqual(mod.SWITCH_WAIT_MS, 120000)
        self.assertIn("deferred: cswitch dev-3(p3); 2 switches already in flight", self.log())
        # after 2 min (not 10) the watchers log their skip; no real wait in the test
        for p in ("p1", "p2"):
            self.e.set_status(p, "working")
        with open(self.H / "cswitch.log", "a", encoding="utf-8") as f:
            for p in ("p1", "p2"):
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {p} skipped: busy (working, -)\n")
        self.mode("p3", "done")
        self.tick(mod=mod, fake_clock=True)
        self.assertEqual(self.switch_calls(), ["3 p1", "3 p2", "3 p3"])  # AC2: p3 got a slot
        self.assertRegex(self.log(), re.compile(r" p3 stub done$", re.M))
        # AC3: p1 and p2 are in backoff (miss 1, 2 ticks), then retried and moved as soon as they are idle
        self.assertIn("backoff: dev-1(p1) skipped: busy (working, -); miss 1, next try in 2 ticks (tick 4)", self.log())
        self.assertEqual(mod.pause(300), 60)  # a busy pane waits: look again soon
        for p in ("p1", "p2"):
            self.mode(p, "done")
            self.e.set_status(p, "idle")
        self.tick(mod=mod, fake_clock=True)  # tick 3, before the backoff is over (tick 4)
        self.assertEqual(self.switch_calls().count("3 p1"), 2)
        self.assertRegex(self.log(), re.compile(r" p1 stub done$", re.M))
        self.assertNotIn("p1", mod.BACKOFF)
        self.assertEqual(mod.pause(300), 300)

    def test_at_most_two_switches_in_flight(self):
        for i in (1, 2, 3):
            self.squad(f"dev-{i}", f"p{i}", IDLE)
            self.mode(f"p{i}", "hang")
        self.tick(fake_clock=True)
        self.assertEqual(self.switch_calls(), ["3 p1", "3 p2"])
        self.assertIn("deferred: cswitch dev-3(p3); 2 switches already in flight", self.log())

    def test_skip_backoff_doubles_to_the_cap_and_done_resets_it(self):
        self.squad("dev-a", "p1", IDLE)
        self.mode("p1", "skip")
        self.e.set_status("p1", "blocked")  # still busy: only the backoff retries it
        mod = self.tick()
        tries = lambda: self.switch_calls().count("3 p1")
        self.assertEqual((tries(), mod.BACKOFF["p1"]), (1, [1, 3]))  # tick 1: next try in 2 ticks
        self.tick(mod=mod)
        self.assertEqual(tries(), 1)  # tick 2: waits
        for want in ([2, 7], [3, 15], [4, 25], [5, 35]):  # 2, 4, 8, then the cap of 10
            mod.TICKNO = mod.BACKOFF["p1"][1] - 2
            self.tick(mod=mod)  # the tick before it is due: no try
            self.assertEqual(tries(), want[0] - 1)
            self.tick(mod=mod)
            self.assertEqual((tries(), mod.BACKOFF["p1"]), (want[0], want))
        self.assertEqual(self.log().count("backoff: dev-a(p1) skipped: busy (blocked, -)"), 5)
        self.assertIn("miss 5, next try in 10 ticks (tick 35)", self.log())
        self.assertNotIn("-> account", self.log().split("backoff")[0])  # a skip never started a switch
        self.mode("p1", "done")
        mod.TICKNO = mod.BACKOFF["p1"][1] - 1
        self.tick(mod=mod)
        self.assertEqual(tries(), 6)
        self.assertNotIn("p1", mod.BACKOFF)

    def test_a_skip_at_the_exit_dialog_keeps_the_backoff_even_when_idle(self):
        self.squad("dev-a", "p1", IDLE)  # herdr shows idle: it cannot see the work behind the dialog
        self.mode("p1", "dialog")
        mod = self.tick(2)
        self.assertEqual(self.switch_calls(), ["3 p1"])
        self.assertEqual(mod.pause(300), 300)

    def test_unreadable_transcript_is_not_pending_and_logs_one_line(self):
        self.squad("dev-a", "p1", None)  # no transcript file for the session
        self.tick()
        self.assertEqual(self.switch_calls(), ["3 p1"])
        self.assertEqual(self.prompts(), [])
        self.assertEqual(self.log().count("p1 dev-a transcript unreadable"), 1)

    def test_unreadable_messages_file_is_not_pending_and_logs_one_line(self):
        self.squad("dev-a", "p1", IDLE)  # SCOPE_DIR has no messages.jsonl
        self.tick()
        self.assertEqual(self.prompts(), [])
        self.assertEqual(self.log().count("p1 dev-a messages.jsonl unreadable"), 1)

    def test_herdr_failure_is_not_pending_and_never_wake_all(self):
        self.squad("dev-a", "p1", CUT_OFF)
        (self.e.stub / "agents.json").unlink()  # agent get/list fail
        self.tick()
        self.assertEqual(self.prompts(), [])
        self.assertIn("herdr agent get failed", self.log())

    def test_marker_older_than_30_minutes_is_deleted_unsent(self):
        self.squad("dev-a", "p1", IDLE)
        (self.H / "wake-pending").mkdir()
        (self.H / "wake-pending" / "p1").write_text(f"{int(time.time()) - 1900} dev-a cut-off\n", encoding="utf-8")
        self.tick()
        self.assertIsNone(self.marker("p1"))
        self.assertEqual(self.prompts(), [])
        self.assertIn("wake marker of dev-a(p1) older than 30 min; deleted unsent", self.log())

    def test_dry_run_writes_and_sends_nothing(self):
        self.squad("dev-a", "p1", CUT_OFF)
        (self.H / "wake-pending").mkdir()
        (self.H / "wake-pending" / "p1").write_text(f"{int(time.time()) - 1900} dev-a cut-off\n", encoding="utf-8")
        r = self.auto("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.switch_calls(), [])
        self.assertEqual(self.prompts(), [])
        self.assertEqual(sorted(os.listdir(self.H / "wake-pending")), ["p1"])  # not even the expiry
        self.assertNotIn("wake", self.log().replace("would cswitch", ""))

    def test_full_chain_real_cswitch_marks_before_exit_and_the_wake_follows_the_batch(self):
        # slow (about 15 s): real cswitch + cwake + cautoswitch against the stub herdr/claude
        pane, sid = ca_stubs.PANE, "25082cb8-e1f2-4ad2-b562-2b271b63e302"
        (self.H / "bin" / "cswitch").unlink()
        (self.H / "bin" / "cswitch").symlink_to(SRC / "bin" / "cswitch")  # the real one
        self.e.set_workspaces_real()
        self.e.set_pane()
        self.e.set_agents()
        self.e.set_transcript(sid, CUT_OFF)
        (self.H / "workspace-default").mkdir(exist_ok=True)
        (self.H / "workspace-default" / "w26").write_text("2\n", encoding="utf-8")
        self.e.set_status(pane, "idle")
        self.e.set_pane_env(pane, SQUAD_NAME="plugin-tech-ca-repo", SCOPE_DIR=str(self.scope))
        self.e.spawn_claude(pane, extra_env={"SQUAD_NAME": "plugin-tech-ca-repo", "HERDR_WORKSPACE_ID": "w26",
                                             "SCOPE_DIR": str(self.scope)})
        r = self.auto(env={"CLAUDE_STUB_MODE": "sleep"})
        self.assertEqual(r.returncode, 0, r.stderr)
        log = self.log()
        self.assertRegex(log, re.compile(rf" {re.escape(pane)} plugin-tech-ca-repo done$", re.M))
        self.assertRegex(log, re.compile(rf" {re.escape(pane)} plugin-tech-ca-repo wake sent$", re.M))
        calls = [c[:2] for c in self.e.herdr_calls() if c[0] == "agent"]
        self.assertLess(calls.index(["agent", "wait"]), calls.index(["agent", "prompt"]))  # wait, /exit ...
        prompts = [c for c in self.e.herdr_calls() if c[:2] == ["agent", "prompt"]]
        self.assertEqual([c[3] for c in prompts][0], "/exit")
        self.assertIn("Your Claude account changed (1 -> 2)", prompts[-1][3])  # after the move, once
        self.assertEqual(len(prompts), 2)

    def test_wakes_go_oldest_marker_first(self):
        self.squad("dev-a", "p1", CUT_OFF)
        self.squad("dev-b", "p2", CUT_OFF)
        self.squad("dev-c", "p3", CUT_OFF)
        for pane, age in (("p1", 30), ("p2", 90), ("p3", 60)):
            (self.H / "wake-pending").mkdir(exist_ok=True)
            (self.H / "wake-pending" / pane).write_text(f"{int(time.time()) - age} dev-x cut-off\n", encoding="utf-8")
        # pre-existing markers keep their epoch (cwake --mark does not reset it)
        self.tick()
        self.assertEqual([p for p, _ in self.prompts()], ["p2", "p3", "p1"])


if __name__ == "__main__":
    unittest.main()
