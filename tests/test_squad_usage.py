"""squad-usage: fixture transcripts in, table / --check rule / roster edit out."""
import json
import os
import runpy
import subprocess
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
import winlaunch

from squadtest import BIN

SCRIPT = BIN / "squad-usage"
T0 = datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc)
NOW = datetime.now(timezone.utc)


def turn(minutes, msg_id, ctx=(2, 1000, 0), out=100, model="claude-sonnet-5-5", effort="medium", base=T0, tool=None, cmd=None, **extra):
    inp, read, write = ctx
    return {"type": "assistant", "timestamp": (base + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z"),
            "effort": effort, "sessionId": "s",
            "message": {"id": msg_id, "model": model,
                        "content": [{"type": "tool_use", "name": tool, "input": {"command": cmd} if cmd else {}}] if tool else [],
                        "usage": {"input_tokens": inp, "cache_read_input_tokens": read,
                                  "cache_creation_input_tokens": write, "output_tokens": out}}, **extra}


class UsageHomeTest(unittest.TestCase):
    def test_get_reads_the_roster_of_scope_dir_before_squad_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            squad, scope = Path(tmp) / "squad", Path(tmp) / "squad" / "scopes" / "sc1"
            scope.mkdir(parents=True)
            head = "| Agent | Role | Scope | Owns | Status | Session |\n|---|---|---|---|---|---|\n"
            (squad / "roster.md").write_text(head + "| dev-1 | dev | flat | x | live | s-flat |\n", encoding="utf-8")
            (scope / "roster.md").write_text(head + "| dev-1 | dev | sc1 | x | live | s-scope |\n", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if not k.startswith(("SQUAD_", "SCOPE_DIR", "GOAL_DIR"))}
            env.update(SQUAD_DIR=str(squad), SCOPE_DIR=str(scope))
            r = winlaunch.run_script(SCRIPT, ["--get", "dev-1"], env=env, text=True, encoding="utf-8", capture_output=True, timeout=10)
            self.assertEqual(r.stdout.split("\t")[2].strip(), "s-scope", r.stderr)
            env.pop("SCOPE_DIR")
            env["GOAL_DIR"] = str(scope)
            r = winlaunch.run_script(SCRIPT, ["--get", "dev-1"], env=env, text=True, encoding="utf-8", capture_output=True, timeout=10)
            self.assertEqual(r.stdout.split("\t")[2].strip(), "s-scope", r.stderr)


class UsageBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = root / "cfg"
        self.proj = self.cfg / "projects" / "-some-cwd"
        self.proj.mkdir(parents=True)
        self.squad = root / "squad"
        self.squad.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("SQUAD_", "SCOPE_DIR", "GOAL_DIR", "CLAUDE_CONFIG_DIR"))}
        self.env["CLAUDE_CONFIG_DIR"] = str(self.cfg)

    def tearDown(self):
        self.tmp.cleanup()

    def transcript(self, sid, lines):
        (self.proj / f"{sid}.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines), encoding="utf-8")

    def run_cli(self, *args):
        return winlaunch.run_script(SCRIPT, [*args], env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=10)


class UsageTest(UsageBase):

    def test_table_totals(self):
        self.transcript("sid-1", [
            {"type": "user", "timestamp": "2026-10-01T09:00:00Z"},
            turn(0, "m1", ctx=(2, 0, 20_000), out=50),
            turn(1, "m1", ctx=(2, 0, 20_000), out=80),  # same message, later line: counts once, final usage
            turn(2, "m2", ctx=(2, 20_000, 40_000), out=100),
            turn(3, "m3", ctx=(2, 60_000, 10_000), out=70),
            turn(5, "syn", model="<synthetic>"),
        ])
        (self.squad / "roster.md").write_text(
            "| Agent | Role | Scope | Owns | Status | Session |\n|---|---|---|---|---|---|\n"
            "| manager | Manager | all | x | live | |\n| dev-1 | Dev | s | y | live | sid-1 |\n", encoding="utf-8")
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertEqual(r.returncode, 0, r.stderr)
        row = next(l for l in r.stdout.splitlines() if l.startswith("dev-1")).split()
        # turns=3, peak=70002 -> 70k, last=70002, out=80+100+70=250 -> 0k, 0 expiries, 0 compactions
        self.assertEqual(row[1], "claude-sonnet-5-5/medium")
        self.assertEqual(row[2], "3")
        self.assertEqual(row[3:6], ["70k", "70k", "70k"])  # peak ctx, max peak, last ctx
        self.assertEqual(row[6:], ["-", "-", "600k", "0k", "0", "0", "0", "1"])  # 1st act, act turn, line, out, expiries, compactions, subagents, sessions
        self.assertNotIn("manager", r.stdout)

    def test_cache_expiry_needs_gap_and_big_write(self):
        self.transcript("sid-1", [
            turn(0, "a", ctx=(2, 0, 50_000)),
            turn(30, "b", ctx=(2, 50_000, 1_000)),               # 30 min gap, small write
            turn(30 + 61, "c", ctx=(2, 0, 52_000)),              # >1h gap, big write -> expiry
            turn(30 + 61 + 90, "d", ctx=(2, 52_000, 500)),       # >1h gap but cache survived -> not an expiry
        ])
        self.env["SQUAD_DIR"] = str(self.squad)
        (self.squad / "roster.md").write_text("| Agent | Session |\n|---|---|\n| dev-1 | sid-1 |\n", encoding="utf-8")
        r = self.run_cli()
        self.assertEqual(r.stdout.splitlines()[1].split()[-4:-2], ["1", "0"])

    def test_compaction_counted_once_per_compaction(self):
        self.transcript("sid-1", [turn(0, "a"), {"type": "system", "subtype": "compact_boundary"},
                                  {"type": "user", "isCompactSummary": True}, turn(1, "b")])
        self.assertEqual(self.run_cli("--check", "sid-1").stdout.strip(), "fresh")
        (self.squad / "roster.md").write_text("| Agent | Session |\n|---|---|\n| dev-1 | sid-1 |\n", encoding="utf-8")
        self.assertEqual(self.run_cli("--squad-dir", str(self.squad)).stdout.splitlines()[1].split()[-3], "1")

    def check(self, sid, *turns):
        self.transcript(sid, list(turns))
        return self.run_cli("--check", sid).stdout.strip()

    def first_act(self, sid, *turns):
        """The `1st act` column of the session's table row: the first action's context, or '-'."""
        self.transcript(sid, list(turns))
        (self.squad / "roster.md").write_text(f"| Agent | Session |\n|---|---|\n| a | {sid} |\n", encoding="utf-8")
        return next(l for l in self.run_cli("--squad-dir", str(self.squad)).stdout.splitlines() if l.startswith("a ")).split()[6]

    def test_the_line_is_600k_whatever_the_first_action(self):
        act = turn(0, "a", ctx=(2, 20_000, 0), tool="Write", base=NOW)          # the old rule: line 70k
        self.assertEqual(self.check("ok", act, turn(1, "b", ctx=(2, 599_000, 0), base=NOW)), "")
        self.assertEqual(self.check("hot", act, turn(1, "b", ctx=(2, 601_000, 0), base=NOW)), "fresh")
        self.assertEqual(self.check("ro", turn(0, "a", ctx=(2, 601_000, 0), tool="Read", base=NOW)), "fresh")

    def test_the_first_action_is_the_first_edit_write_or_send_not_a_read(self):
        reads = turn(0, "r", ctx=(2, 30_000, 0), tool="Read", base=NOW)         # a read is not an action
        act = turn(1, "a", ctx=(2, 80_000, 0), tool="SendMessage", base=NOW)
        later = turn(2, "b", ctx=(2, 120_000, 0), tool="Write", base=NOW)       # a later action does not move it
        self.assertEqual(self.first_act("s", reads, act, later), "80k")

    def test_a_state_changing_bash_call_is_the_first_action_when_no_action_tool_ran(self):
        read = turn(0, "r", ctx=(2, 30_000, 0), tool="Bash", cmd="squad-usage; ls", base=NOW)   # a read: no action
        spawn = turn(1, "a", ctx=(2, 70_000, 0), tool="Bash", cmd="cd /x && bin/squad-spawn dev", base=NOW)
        self.assertEqual(self.first_act("b1", read, spawn), "70k")
        for c in ("git commit -m x", "git merge main", "squad-inbox add y"):
            self.assertEqual(self.first_act("g", turn(0, "a", ctx=(2, 70_000, 0), tool="Bash", cmd=c, base=NOW)), "70k", c)
        for c in ("ls squad-spawn", "echo git commit", "git -C d commit", "X=1 squad-spawn a", "squad-ledger", "cat x && squad-close"):
            self.assertEqual(self.first_act("r", turn(0, "a", ctx=(2, 70_000, 0), tool="Bash", cmd=c, base=NOW)), "-", c)
        self.assertEqual(self.first_act("bad", turn(0, "a", ctx=(2, 70_000, 0), tool="Bash", base=NOW)), "-")  # no command: no crash

    def test_whichever_of_an_action_tool_or_a_bash_action_comes_first_is_the_first_action(self):
        bash = turn(0, "a", ctx=(2, 60_000, 0), tool="Bash", cmd="squad-label x", base=NOW)
        write = turn(1, "b", ctx=(2, 80_000, 0), tool="Write", base=NOW)
        self.assertEqual(self.first_act("bw", bash, write), "60k")
        self.assertEqual(self.first_act("wb", turn(0, "a", ctx=(2, 50_000, 0), tool="Write", base=NOW),
                                        turn(1, "b", ctx=(2, 80_000, 0), tool="Bash", cmd="squad-label x", base=NOW)), "50k")

    def test_table_shows_the_first_action_context_and_the_line(self):
        self.transcript("sid-1", [turn(0, "a", ctx=(2, 0, 20_000), tool="Bash", cmd="squad-spawn x"),
                                  turn(1, "b", ctx=(2, 20_000, 5_000))])
        self.transcript("sid-2", [turn(0, "a", ctx=(2, 0, 30_000), tool="Read")])
        self.transcript("sid-3", [turn(0, "a", ctx=(2, 0, 150_000), tool="Write")])
        (self.squad / "roster.md").write_text("| Agent | Session |\n|---|---|\n| mgr | sid-1 |\n| ro | sid-2 |\n"
                                              "| late | sid-3 |\n| gone | nope |\n", encoding="utf-8")
        out = self.run_cli("--squad-dir", str(self.squad)).stdout.splitlines()
        head = out[0].split("  ")
        self.assertEqual([h.strip() for h in head if h.strip()][5:9], ["last ctx", "1st act", "act turn", "line"])
        cols = lambda n: next(l for l in out if l.startswith(n)).split()
        self.assertEqual(cols("mgr")[6:9], ["20k", "1", "600k"])
        self.assertEqual(cols("ro")[6:9], ["-", "-", "600k"])
        self.assertEqual(cols("late")[6:9], ["150k", "1", "600k"])
        self.assertEqual(cols("gone")[1:], ["no", "transcript"] + ["-"] * 12)

    def test_a_subagent_action_does_not_set_the_line(self):
        side = turn(0, "s", ctx=(2, 20_000, 0), tool="Write", base=NOW, isSidechain=True)
        self.assertEqual(self.first_act("sub", side, turn(1, "b", ctx=(2, 100_000, 0), base=NOW)), "-")  # no own action

    def test_an_idle_session_past_its_line_is_fresh_there_is_no_idle_line(self):
        old = NOW - timedelta(hours=3)
        act = turn(0, "a", ctx=(2, 60_000, 0), tool="Write", base=old)
        self.assertEqual(self.check("idle-over", act, turn(0, "b", ctx=(2, 0, 615_000), base=NOW)), "fresh")
        self.assertEqual(self.check("idle-under", act, turn(0, "b", ctx=(2, 0, 585_000), base=NOW)), "")

    def test_check_unknown_session_prints_nothing(self):
        r = self.run_cli("--check", "nope")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_check_with_explicit_transcript(self):
        p = Path(self.tmp.name) / "elsewhere.jsonl"
        p.write_text(json.dumps(turn(0, "a", ctx=(2, 610_000, 0))) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("--check", "x", "--transcript", str(p)).stdout.strip(), "fresh")

    def test_set_session_updates_row_adds_column_and_appends(self):
        roster = self.squad / "roster.md"
        roster.write_text("# Roster\n\n| Agent | Role | Scope | Owns | Status |\n|---|---|---|---|---|\n"
                          "| manager | Manager | all | x | live |\n", encoding="utf-8")
        self.env["SQUAD_DIR"] = str(self.squad)
        self.run_cli("--set-session", "manager", "sid-m")
        self.run_cli("--set-session", "dev-1", "sid-d", "--role", "Dev", "--scope", "s")
        self.run_cli("--set-session", "dev-1", "sid-d2")
        lines = roster.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "# Roster")
        self.assertEqual(lines[2], "| Agent | Role | Scope | Owns | Status | Session |")
        self.assertEqual(lines[4], "| manager | Manager | all | x | live | sid-m |")
        self.assertEqual(lines[5], "| dev-1 | Dev | s |  | live | sid-d2 |")
        self.assertEqual(len(lines), 6)

    def locked_roster(self):
        roster = self.squad / "roster.md"
        roster.write_text("| Agent | Session |\n|---|---|\n| dev-1 | old |\n", encoding="utf-8")
        (self.squad / "roster.md.lock").mkdir()
        self.env["SQUAD_DIR"] = str(self.squad)
        return roster

    def test_set_session_waits_for_the_roster_lock(self):
        roster = self.locked_roster()
        roster.chmod(0o640)
        before, start = roster.read_bytes(), time.monotonic()
        p = subprocess.Popen(winlaunch.command(SCRIPT, "--set-session", "dev-1", "new"), env=winlaunch.env_for(self.env))
        self.addCleanup(p.kill)
        time.sleep(1)
        self.assertIsNone(p.poll())
        self.assertEqual(roster.read_bytes(), before)
        (self.squad / "roster.md.lock").rmdir()
        self.assertEqual(p.wait(timeout=10), 0)
        self.assertLess(time.monotonic() - start, 5)  # written on release, not by breaking the lock
        self.assertIn("| dev-1 | new |", roster.read_text(encoding="utf-8"))
        self.assertEqual(os.listdir(self.squad), ["roster.md"])  # no lock, no temp file
        if os.name != "nt":
            self.assertEqual(roster.stat().st_mode & 0o777, 0o640)

    def test_set_session_breaks_a_lock_nobody_removes(self):
        roster = self.locked_roster()
        r = self.run_cli("--set-session", "dev-1", "new")  # run_cli times out at 10 s
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| dev-1 | new |", roster.read_text(encoding="utf-8"))
        self.assertEqual(os.listdir(self.squad), ["roster.md"])

    def test_set_session_keeps_every_row_of_calls_waiting_on_a_left_behind_lock(self):
        roster = self.locked_roster()
        calls = [subprocess.Popen(winlaunch.command(SCRIPT, "--set-session", f"a{i}", f"s{i}"),
                                  env=winlaunch.env_for(self.env)) for i in range(12)]
        for p in calls:
            self.addCleanup(p.kill)
        self.assertEqual([p.wait(timeout=30) for p in calls], [0] * 12)
        rows = [[c.strip() for c in l.split("|")[1:3]] for l in roster.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted(r for r in rows if r[0].startswith("a")), sorted([f"a{i}", f"s{i}"] for i in range(12)))
        self.assertEqual(os.listdir(self.squad), ["roster.md"])

    def test_set_session_retries_a_replace_a_reader_blocks(self):
        roster = self.locked_roster()
        (self.squad / "roster.md.lock").rmdir()
        set_session = runpy.run_path(str(SCRIPT))["set_session"]
        real, calls = os.replace, []

        def blocked_once(src, dst):
            calls.append(src)
            if len(calls) == 1:
                raise PermissionError("held by a reader")
            real(src, dst)

        with mock.patch("os.replace", blocked_once):
            set_session(roster, "dev-1", "new")
        self.assertEqual(len(calls), 2)
        self.assertIn("| dev-1 | new |", roster.read_text(encoding="utf-8"))
        self.assertEqual(os.listdir(self.squad), ["roster.md"])


class OrphanFreshTest(UsageBase):
    """A `fresh` with no later `respawn` or `retire` of the same agent is flagged; real log lines of this repo's squads."""
    FRESH = ('{"ts":"2026-11-21T10:00:00.000Z","agent":"dev-1","role":"dev","session":"s1","rule":"fresh","ctx":120000,'
             '"line":110000,"turns":40,"action":"x"}')
    RESPAWN = '{"ts":"2026-11-21T10:05:00.000Z","agent":"dev-1","role":"dev","rule":"respawn"}'

    def table_out(self, log):
        (self.squad / "roster.md").write_text("| Agent | Session |\n|---|---|\n| dev-1 | s1 |\n", encoding="utf-8")
        self.transcript("s1", [turn(0, "a")])
        if log is not None:
            (self.squad / "usage-events.jsonl").write_text(log, encoding="utf-8")
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_flags_a_fresh_only_while_no_respawn_or_retire_follows(self):
        self.assertIn("note: fresh with no later respawn or retire: dev-1 (120k/110k)", self.table_out(self.FRESH + "\n"))
        self.assertNotIn("no later respawn", self.table_out(self.FRESH + "\n" + self.RESPAWN + "\n"))
        retire = self.RESPAWN.replace('"respawn"', '"retire"')
        self.assertNotIn("no later respawn", self.table_out(self.FRESH + "\n" + retire + "\n"))

    def test_a_missing_empty_or_corrupt_log_is_no_error_and_no_flag(self):
        for log in (None, "", "\nnot json\n[1]\n42\n" + self.FRESH.replace('"agent":"dev-1"', '"agent":7') + "\n"):
            self.assertNotIn("no later respawn", self.table_out(log))

    def test_check_detail_adds_ctx_line_and_turns_while_check_stays_one_word(self):
        self.transcript("s1", [turn(0, "a", ctx=(2, 0, 20_000), tool="Write", base=NOW), turn(1, "b", ctx=(2, 20_000, 600_000), base=NOW)])
        self.assertEqual(self.run_cli("--check", "s1").stdout, "fresh\n")
        self.assertEqual(self.run_cli("--check-detail", "s1").stdout, "fresh\t620002\t600000\t2\n")

    def test_check_detail_prints_none_with_the_numbers_when_no_rule_fires(self):  # ticket 09: the hook's stamp
        self.transcript("s1", [turn(0, "a", ctx=(2, 0, 20_000), tool="Write", base=NOW), turn(1, "b", ctx=(2, 20_000, 10_000), base=NOW)])
        self.assertEqual(self.run_cli("--check", "s1").stdout, "")
        self.assertEqual(self.run_cli("--check-detail", "s1").stdout, "none\t30002\t600000\t2\n")
        self.assertEqual(self.run_cli("--check-detail", "missing").stdout, "")


class UndercountTest(UsageBase):
    """AT-05: subagents, every session of an agent, symlinked config dirs."""

    def roster(self, *rows):
        (self.squad / "roster.md").write_text("| Agent | Session |\n|---|---|\n" + "".join(f"| {a} | {s} |\n" for a, s in rows), encoding="utf-8")

    def named(self, sid, name, lines, proj=None):
        self.transcript(sid, [{"type": "agent-name", "agentName": name, "sessionId": sid}] + lines)

    def table(self):
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertEqual(r.returncode, 0, r.stderr)
        head = r.stdout.splitlines()[0]
        return {l.split()[0]: l.split() for l in r.stdout.splitlines()[1:]}, head

    def sub(self, sid, name, lines):
        d = self.proj / sid / "subagents"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{name}.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines), encoding="utf-8")

    def test_subagent_file_adds_and_duplicates_count_once(self):
        self.transcript("s1", [turn(0, "m1", out=100), turn(1, "m2", ctx=(2, 5000, 0), out=200)])
        self.sub("s1", "agent-a", [turn(2, "x1", out=1000, isSidechain=True), turn(3, "x1", out=3000, isSidechain=True),
                                   turn(4, "x2", out=1000, isSidechain=True)])
        self.roster(("dev-1", "s1"))
        rows, head = self.table()
        row = rows["dev-1"]
        self.assertEqual(row[2], "2")                    # turns: main thread only
        self.assertEqual(row[9], "4k")                   # out: 100+200+3000 (max of x1's lines)+1000 = 4300
        self.assertEqual(row[-2], "4k")                  # subagents: their output tokens, 4000
        self.assertIn("turns = main-thread", self.run_cli("--squad-dir", str(self.squad)).stdout)
        self.assertEqual(row[4], "5k")                   # last ctx is the agent's own, not the subagent's

    def test_sidechain_line_in_the_main_file_counts_as_subagent(self):
        self.transcript("s1", [turn(0, "m1"), turn(1, "side", isSidechain=True, ctx=(2, 90_000, 0))])
        self.roster(("dev-1", "s1"))
        row = self.table()[0]["dev-1"]
        self.assertEqual((row[2], row[3], row[-2]), ("1", "1k", "100"))

    def test_sessions_with_the_same_agent_name_sum(self):
        self.named("old", "dev-1", [turn(0, "a", ctx=(2, 90_000, 0), out=1000), turn(1, "b", ctx=(2, 91_000, 0), out=1000)])
        self.named("new", "dev-1", [turn(0, "c", ctx=(2, 5000, 0), out=2000, base=T0 + timedelta(days=1), model="m-new")])
        self.named("other", "dev-2", [turn(0, "d", out=50_000)])
        self.roster(("dev-1", "new"), ("dev-2", "other"))
        rows, _ = self.table()
        self.assertEqual(rows["dev-1"][1], "m-new/medium")
        self.assertEqual((rows["dev-1"][2], rows["dev-1"][3], rows["dev-1"][5], rows["dev-1"][9]), ("3", "5k", "5k", "4k"))  # ctx from the newest session
        self.assertEqual((rows["dev-2"][2], rows["dev-2"][9]), ("1", "50k"))

    @unittest.skipIf(os.name == "nt", "os.symlink needs Developer Mode or admin (WinError 1314)")
    def test_symlinked_projects_dir_gives_same_numbers(self):
        self.named("s1", "dev-1", [turn(0, "a", out=1000), turn(1, "b", out=1000)])
        self.roster(("dev-1", "s1"))
        real = self.table()[0]
        alias = Path(self.tmp.name) / "cfg2"
        (alias).mkdir()
        os.symlink(self.cfg / "projects", alias / "projects")
        self.env["CLAUDE_CONFIG_DIR"] = str(alias)
        self.assertEqual(self.table()[0], real)
        self.assertEqual(real["dev-1"][2], "2")

    def test_same_name_in_another_project_dir_is_not_summed(self):
        other = self.cfg / "projects" / "-another-squad"
        other.mkdir()
        wt = self.cfg / "projects" / "-some-cwd--worktrees-sc-dev-1"
        wt.mkdir()
        rec = {"type": "agent-name", "agentName": "dev-1"}
        (other / "x.jsonl").write_text(json.dumps(rec) + "\n" + json.dumps(turn(0, "z", out=9000)) + "\n", encoding="utf-8")
        (wt / "w.jsonl").write_text(json.dumps(rec) + "\n" + json.dumps(turn(0, "w", out=2000)) + "\n", encoding="utf-8")
        self.named("mine", "dev-1", [turn(0, "a", out=1000)])
        self.roster(("dev-1", "mine"))
        row = self.table()[0]["dev-1"]
        self.assertEqual((row[2], row[9]), ("2", "3k"))   # own dir + its worktree dir, not -another-squad

    def test_missing_roster_session_is_reported_not_guessed(self):
        self.named("x", "dev-1", [turn(0, "a")])
        self.roster(("dev-1", "gone"))
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertIn("no transcript", r.stdout)
        self.assertIn("could not be told", r.stdout)

    def test_two_paths_for_one_session_id_take_the_sorted_first(self):
        for d, ctx in (("-b-cwd", 5000), ("-a-cwd", 610_000)):
            (self.cfg / "projects" / d).mkdir()
            (self.cfg / "projects" / d / "dup.jsonl").write_text(json.dumps(turn(0, "a", ctx=(2, ctx, 0), base=NOW)) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("--check", "dup").stdout.strip(), "fresh")   # -a-cwd wins

    def test_one_session_no_subagents_is_todays_table(self):
        self.transcript("s1", [turn(0, "a", ctx=(2, 0, 20_000), out=50), turn(1, "b", ctx=(2, 20_000, 40_000), out=100)])
        self.roster(("dev-1", "s1"))
        rows, head = self.table()
        self.assertEqual(head.split()[:3], ["agent", "model/effort", "turns"])
        self.assertEqual(rows["dev-1"], ["dev-1", "claude-sonnet-5-5/medium", "2", "60k", "60k", "60k", "-", "-", "600k", "0k", "0", "0", "0", "1"])

    def test_sessions_column_and_flag_list_each_session_and_agree_with_the_row(self):
        self.named("old", "dev-1", [turn(0, "a", ctx=(2, 90_000, 0)), turn(1, "b", ctx=(2, 91_000, 0))])
        self.named("new", "dev-1", [turn(0, "c", ctx=(2, 5000, 0), base=T0 + timedelta(days=1))])
        self.named("empty", "dev-1", [])   # no usable lines: skipped, no crash
        self.roster(("dev-1", "new"))
        rows, head = self.table()
        self.assertEqual((head.split()[-1], rows["dev-1"][-1]), ("sessions", "2"))
        r = self.run_cli("--squad-dir", str(self.squad), "--sessions", "dev-1")
        self.assertEqual(r.returncode, 0, r.stderr)
        lst = [l.split() for l in r.stdout.splitlines()[1:]]
        self.assertEqual([(x[0], x[1], x[5]) for x in lst], [("1", "91k", "2"), ("2", "5k", "1")])   # oldest first
        self.assertEqual(sum(int(x[5]) for x in lst), int(rows["dev-1"][2]))   # turns sum = row turns
        self.assertEqual(lst[-1][1], rows["dev-1"][3])                         # newest session's peak = row peak ctx

    def test_peak_ctx_is_the_newest_session_and_max_peak_the_largest(self):
        self.named("old", "dev-1", [turn(0, "a", ctx=(2, 331_000, 0))])
        self.named("new", "dev-1", [turn(0, "b", ctx=(2, 61_000, 0), base=T0 + timedelta(days=1))])
        self.roster(("dev-1", "new"))
        rows, head = self.table()
        self.assertEqual(head.split()[3:7], ["peak", "ctx", "max", "peak"])
        self.assertEqual(rows["dev-1"][3:5], ["61k", "331k"])

    def spawn_event(self, agent, session, ts="2026-10-01T09:00:00Z", rule="spawn"):
        with open(self.squad / "usage-events.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": ts, "agent": agent, "rule": rule, "session": session}) + "\n")

    def test_a_roster_session_without_transcript_falls_back_to_the_newest_spawn_session_with_one(self):
        self.named("first", "ux", [turn(0, "a", ctx=(2, 40_000, 0))])
        self.named("second", "ux", [turn(0, "b", ctx=(2, 50_000, 0), base=T0 + timedelta(days=1))])
        self.spawn_event("ux", "first")
        self.spawn_event("ux", "second", ts="2026-10-02T09:00:00Z")
        self.spawn_event("ux", "never-written", ts="2026-10-03T09:00:00Z")   # newer, but no transcript: skipped
        self.named("elsewhere", "other", [turn(0, "c", ctx=(2, 90_000, 0), base=T0 + timedelta(days=5))])
        self.spawn_event("other", "elsewhere", ts="2026-10-04T09:00:00Z")    # newest, has a transcript, another agent: ignored
        self.roster(("ux", "lazy-respawn-no-transcript"))
        rows, _ = self.table()
        self.assertEqual((rows["ux"][2], rows["ux"][3], rows["ux"][-1]), ("2", "50k", "2"))
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertNotIn("could not be told", r.stdout)
        lst = [l.split() for l in self.run_cli("--squad-dir", str(self.squad), "--sessions", "ux").stdout.splitlines()[1:]]
        self.assertEqual([(x[0], x[1]) for x in lst], [("1", "40k"), ("2", "50k")])

    def test_retired_agents_from_spawn_rows_follow_the_live_rows_and_list_sessions(self):
        self.named("live-s", "ux", [turn(0, "a", ctx=(2, 40_000, 0))])
        self.named("gone-1", "old-dev", [turn(0, "b", ctx=(2, 30_000, 0))])
        self.named("gone-2", "old-dev", [turn(0, "c", ctx=(2, 80_000, 0), base=T0 + timedelta(days=1))])
        self.roster(("ux", "live-s"))
        self.spawn_event("ux", "live-s")                  # in the roster and the log: one row
        self.spawn_event("old-dev", "gone-1")
        self.spawn_event("old-dev", "gone-2", ts="2026-10-02T09:00:00Z")   # several spawns: one agent
        r = self.run_cli("--squad-dir", str(self.squad))
        lines = r.stdout.splitlines()
        self.assertEqual([l.split()[0] for l in lines[1:3]], ["ux", "old-dev"])
        self.assertEqual(lines[2].split()[1], "(retired)")
        self.assertEqual(sum(l.startswith(("ux ", "old-dev ")) for l in lines), 2)
        out = self.run_cli("--squad-dir", str(self.squad), "--sessions", "old-dev").stdout.splitlines()[1:]
        self.assertEqual([(l.split()[0], l.split()[1]) for l in out], [("1", "30k"), ("2", "80k")])

    def test_a_corrupt_log_lists_only_the_roster(self):
        self.named("live-s", "ux", [turn(0, "a", ctx=(2, 40_000, 0))])
        self.roster(("ux", "live-s"))
        with open(self.squad / "usage-events.jsonl", "w", encoding="utf-8") as f:
            f.write('garbage\n[1]\n{"rule": "spawn"}\n{"rule": "spawn", "agent": 3}\n')
        rows, _ = self.table()
        self.assertEqual([k for k in rows if k != "note:"], ["ux"])

    def test_no_spawn_event_with_a_transcript_keeps_no_transcript_and_the_footer(self):
        self.spawn_event("ux", "never-written")
        self.spawn_event("ux", "x", rule="respawn")
        self.roster(("ux", "gone"))
        r = self.run_cli("--squad-dir", str(self.squad))
        self.assertIn("no transcript", r.stdout)
        self.assertIn("could not be told", r.stdout)

    def test_help_says_what_the_peak_and_first_action_columns_count(self):
        out = self.run_cli("--help").stdout
        for col in ("peak ctx", "max peak", "1st act"):
            self.assertIn(col, out)

    def start_and_act(self, lines):
        self.named("s1", "dev-1", lines)
        self.roster(("dev-1", "s1"))
        out = self.run_cli("--squad-dir", str(self.squad), "--sessions", "dev-1").stdout.splitlines()
        self.assertEqual(out[0].split("  ")[:5], ["session", "peak ctx", "start", "1st act", "act turn"])
        return out[1].split()[2:5], next(l for l in self.run_cli("--squad-dir", str(self.squad)).stdout.splitlines()
                                         if l.startswith("dev-1")).split()[7]

    def test_act_turn_counts_main_thread_turns_up_to_the_first_action_and_start_is_the_first_turn(self):
        sess, table = self.start_and_act([turn(0, "a", ctx=(2, 30_000, 0), tool="Read"), turn(1, "b", ctx=(2, 40_000, 0), tool="Read"),
                                          turn(2, "c", ctx=(2, 45_000, 0), tool="Edit")])
        self.assertEqual((sess, table), (["30k", "45k", "3"], "3"))

    def test_a_leading_sidechain_turn_does_not_shift_act_turn_or_start(self):
        sess, table = self.start_and_act([turn(0, "x", ctx=(2, 99_000, 0), tool="Edit", isSidechain=True),
                                          turn(1, "a", ctx=(2, 30_000, 0), tool="Read"), turn(2, "b", ctx=(2, 40_000, 0), tool="Write")])
        self.assertEqual((sess, table), (["30k", "40k", "2"], "2"))

    def test_a_synthetic_turn_is_not_a_turn_so_act_turn_agrees_with_the_turns_column(self):
        sess, table = self.start_and_act([turn(0, "syn", model="<synthetic>", ctx=(0, 0, 0), tool="Edit"),
                                          turn(1, "a", ctx=(2, 30_000, 0), tool="Read"), turn(2, "b", ctx=(2, 40_000, 0), tool="Edit")])
        self.assertEqual((sess, table), (["30k", "40k", "2"], "2"))

    def test_no_action_gives_a_dash_for_act_turn(self):
        sess, table = self.start_and_act([turn(0, "a", ctx=(2, 30_000, 0), tool="Read"), turn(1, "b", ctx=(2, 40_000, 0))])
        self.assertEqual((sess, table), (["30k", "-", "-"], "-"))

    def test_a_message_over_several_lines_keeps_the_max_for_start_and_act_ctx(self):
        sess, _ = self.start_and_act([turn(0, "a", ctx=(2, 10_000, 0)), turn(1, "a", ctx=(2, 30_000, 0)), turn(2, "a", ctx=(2, 20_000, 0)),
                                      turn(3, "b", ctx=(2, 40_000, 0), tool="Edit"), turn(4, "b", ctx=(2, 50_000, 0))])
        self.assertEqual(sess, ["30k", "50k", "2"])

    def test_start_and_act_ctx_of_an_advisor_turn_are_the_last_message_pass(self):
        def advised(minutes, mid, first, last, **kw):
            o = turn(minutes, mid, ctx=(4, first + last, 0), **kw)  # the top-level usage adds up both passes
            o["message"]["usage"]["iterations"] = [
                {"type": t, "input_tokens": 2, "cache_read_input_tokens": n, "cache_creation_input_tokens": 0}
                for t, n in (("message", first), ("advisor_message", 77_000), ("message", last))]
            return o

        sess, table = self.start_and_act([advised(0, "a", 29_000, 30_000), advised(1, "b", 44_000, 45_000, tool="Edit")])
        self.assertEqual((sess, table), (["30k", "45k", "2"], "2"))

    def test_check_ignores_other_sessions_and_subagents(self):
        self.named("old", "dev-1", [turn(0, "a", ctx=(2, 610_000, 0), base=NOW)])
        self.named("new", "dev-1", [turn(0, "b", ctx=(2, 5000, 0), base=NOW)])
        self.sub("new", "agent-a", [turn(0, "x", ctx=(2, 610_000, 0), base=NOW, isSidechain=True)])
        self.assertEqual(self.run_cli("--check", "new").stdout, "")
        self.assertEqual(self.run_cli("--check", "old").stdout.strip(), "fresh")


if __name__ == "__main__":
    unittest.main()
