"""hooks/herdr-bg: reports the bg token of a session's background shells and monitors to herdr (stub herdr on PATH).

Skips when bash or jq is missing, unless SQUAD_REQUIRE_CLAUDE=1 (the full `--tz` run): then it fails.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import winlaunch

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "herdr-bg"
JQ = shutil.which("jq")
BASH = winlaunch.bash()  # Git bash on Windows, never the WSL launcher (tests/test_no_bare_bash.py)


def setUpModule():
    missing = [n for n, exe in {"jq": "jq", "bash": BASH}.items() if not shutil.which(exe)]
    if missing:
        if os.environ.get("SQUAD_REQUIRE_CLAUDE") == "1":
            raise AssertionError("SQUAD_REQUIRE_CLAUDE=1 but not on PATH: " + ", ".join(missing))
        raise unittest.SkipTest("herdr-bg needs bash and jq, missing: " + ", ".join(missing))


class HerdrBgTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.tasks = self.tmp / "tasks" / "s1" / "tasks"
        self.tasks.mkdir(parents=True)
        self.log = self.tmp / "calls.log"
        stub = self.tmp / "bin" / "herdr"
        stub.parent.mkdir()
        stub.write_text('#!/bin/sh\necho "$*" >>"$HERDR_STUB_LOG"\n')
        stub.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{stub.parent}{os.pathsep}{os.environ['PATH']}",
                        HERDR_STUB_LOG=str(self.log), HERDR_ENV="1", HERDR_PANE_ID="w1:p1",
                        HERDR_BG_STATE_DIR=str(self.tmp / "state"),
                        HERDR_BG_TASKS_GLOB=(self.tmp / "tasks" / "%s" / "tasks").as_posix())

    def fire(self, payload, env=None):
        return subprocess.run([BASH, str(SCRIPT), "hook"], input=json.dumps(payload), text=True,
                              capture_output=True, env=env or self.env, timeout=30)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def bash_payload(self, tid="b1"):
        return {"session_id": "s1", "tool_name": "Bash",
                "tool_input": {"command": "sleep 99", "run_in_background": True},
                "tool_response": {"backgroundTaskId": tid}}

    def test_a_background_bash_reports_one_shell(self):
        (self.tasks / "b1.output").write_text("")
        self.fire(self.bash_payload())
        self.assertEqual(self.calls()[-1],
                         "pane report-metadata w1:p1 --source herdr-bg --token bg=⏵ 1 shell --ttl-ms 3600000")

    def test_a_windows_powershell_shell_is_found_in_temp_claude_without_uid(self):
        # Windows: no HERDR_BG_TASKS_GLOB override, the folder is %LOCALAPPDATA%/Temp/claude (no -<uid>).
        tasks = self.tmp / "local" / "Temp" / "claude" / "proj" / "s-win-1" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "p1.output").write_text("")
        env = dict(self.env, LOCALAPPDATA=str(self.tmp / "local"))
        del env["HERDR_BG_TASKS_GLOB"]
        self.fire({"session_id": "s-win-1", "tool_name": "PowerShell", "tool_input": {"command": "python x.py"},
                   "tool_response": {"backgroundTaskId": "p1"}}, env)
        self.assertIn("bg=⏵ 1 shell", self.calls()[-1])

    def test_b_exit_marker_then_stop_clears(self):
        out = self.tasks / "b1.output"
        out.write_text("")
        self.fire(self.bash_payload())
        out.write_text("done\n[exited with code 0]\n")
        self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        self.assertIn("--clear-token bg", self.calls()[-1])

    def test_b_killed_marker_then_stop_clears(self):  # followups 31 AC3: TaskStop on a killed shell fails, so no hook removes the row
        out = self.tasks / "b1.output"
        out.write_text("")
        self.fire(self.bash_payload())
        out.write_text("half a line\n[killed]\n")
        self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        self.assertIn("--clear-token bg", self.calls()[-1])
        self.assertEqual(self.rows(), [])

    def test_c_taskstop_clears(self):
        (self.tasks / "b1.output").write_text("")
        self.fire(self.bash_payload())
        self.fire({"session_id": "s1", "tool_name": "TaskStop", "tool_input": {"task_id": "b1"}})
        self.assertIn("--clear-token bg", self.calls()[-1])

    def test_d_same_task_twice_counts_once(self):
        # Two hook lines (settings.json and the plugin) record one task twice.
        (self.tasks / "b1.output").write_text("")
        self.fire(self.bash_payload())
        self.fire(self.bash_payload())
        self.assertIn("--token bg=⏵ 1 shell ", self.calls()[-1])

    def test_e_no_herdr_env_is_silent(self):
        (self.tasks / "b1.output").write_text("")
        env = {k: v for k, v in self.env.items() if k != "HERDR_ENV"}
        r = self.fire(self.bash_payload(), env)
        self.assertEqual((r.returncode, r.stdout, r.stderr, self.calls()), (0, "", "", []))

    def test_e_no_jq_is_silent(self):
        bindir = self.tmp / "nojq"
        bindir.mkdir()
        for name in ("bash", "date", "mktemp", "grep", "awk", "sed", "mv", "touch", "mkdir",
                     "head", "cat", "id", "env"):
            real = shutil.which(name)
            if real:
                (bindir / name).symlink_to(real)
        env = dict(self.env, PATH=str(bindir))
        (self.tasks / "b1.output").write_text("")
        r = self.fire(self.bash_payload(), env)
        self.assertEqual((r.returncode, r.stdout, r.stderr, self.calls()), (0, "", "", []))

    # -- Monitor rows: no .output file, kept until their expiry (5th column) --

    def monitor_payload(self, tid="m1", **tool_input):
        return {"session_id": "s1", "tool_name": "Monitor",
                "tool_input": dict({"description": "watch", "command": "tail -f x"}, **tool_input),
                "tool_response": {"taskId": tid}}

    def rows(self):
        f = self.tmp / "state" / "s1.tsv"
        return [r.split("\t") for r in f.read_text().splitlines()] if f.exists() else []

    def test_f_monitor_without_output_file_is_kept(self):  # AC1
        self.fire(self.monitor_payload(timeout_ms=300000))
        (row,) = self.rows()
        self.assertEqual(row[:2] + row[3:4], ["m1", "monitor", "watch"])
        self.assertEqual(len(row), 5)
        self.assertAlmostEqual(int(row[4]) - int(row[2]), 300, delta=3)
        self.assertEqual(self.calls()[-1],
                         "pane report-metadata w1:p1 --source herdr-bg --token bg=⏵ 1 monitor --ttl-ms 3600000")

    def test_g_timeout_ms_string_equals_number(self):  # AC2
        self.fire(self.monitor_payload(timeout_ms=60000))
        self.fire(self.monitor_payload("m2", timeout_ms="60000"))
        a, b = self.rows()
        self.assertEqual((len(a), len(b)), (5, 5))
        for row in (a, b):
            self.assertAlmostEqual(int(row[4]) - int(row[2]), 60, delta=3)

    def test_h_missing_or_bad_timeout_defaults_to_five_minutes(self):
        for i, kw in enumerate(({}, {"timeout_ms": "soon"}, {"timeout_ms": -5})):
            self.fire(self.monitor_payload(f"m{i}", **kw))
        self.assertEqual(len(self.rows()), 3)
        for row in self.rows():
            self.assertAlmostEqual(int(row[4]) - int(row[2]), 300, delta=3)

    def test_i_expired_monitor_is_dropped(self):  # AC3
        self.fire(self.monitor_payload())
        state = self.tmp / "state" / "s1.tsv"
        row = self.rows()[0]
        row[4] = str(int(row[2]) - 1)
        state.write_text("\t".join(row) + "\n")
        self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        self.assertIn("--clear-token bg", self.calls()[-1])
        self.assertEqual(self.rows(), [])

    def test_j_persistent_true_and_string_last_an_hour(self):  # AC4
        self.fire(self.monitor_payload("m1", persistent=True))
        self.fire(self.monitor_payload("m2", persistent="true", timeout_ms=1000))
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertAlmostEqual(int(row[4]) - int(row[2]), 3600, delta=3)

    def test_k_taskstop_removes_a_monitor(self):  # AC5
        self.fire(self.monitor_payload())
        self.assertEqual(len(self.rows()), 1)
        self.fire({"session_id": "s1", "tool_name": "TaskStop", "tool_input": {"task_id": "m1"}})
        self.assertIn("--clear-token bg", self.calls()[-1])
        self.assertEqual(self.rows(), [])

    def test_l_shell_and_monitor_together(self):  # AC6
        out = self.tasks / "b1.output"
        out.write_text("")
        self.fire(self.bash_payload())
        self.fire(self.monitor_payload())
        self.assertIn("--token bg=⏵ 1 shell · 1 monitor ", self.calls()[-1])
        out.write_text("[exited with code 0]\n")
        self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        self.assertIn("--token bg=⏵ 1 monitor ", self.calls()[-1])
        self.assertEqual([r[0] for r in self.rows()], ["m1"])

    def test_m_old_four_column_monitor_row_is_dropped(self):  # AC7
        state = self.tmp / "state"
        state.mkdir()
        (state / "s1.tsv").write_text("m9\tmonitor\t1\twatch\nm8\tmonitor\t1\t\n")
        r = self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.rows(), [])
        self.assertIn("--clear-token bg", self.calls()[-1])

    def test_n_monitor_with_empty_label_keeps_five_columns(self):
        self.fire(self.monitor_payload(description="", command=""))
        self.fire({"session_id": "s1", "hook_event_name": "Stop"})
        (row,) = self.rows()
        self.assertEqual((len(row), row[3]), (5, ""))


if __name__ == "__main__":
    unittest.main()
