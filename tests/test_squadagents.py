"""squadagents: herdr's agent list, for the watchdog and squad-tree. An answer that cannot be read is a reason, never an error."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bin"))
import squadagents as ag  # noqa: E402

HERDR = HERE / "fixtures" / "herdr"
EMPTY = '{"id": "cli:agent:list", "result": {"agents": []}}'


class Agents(unittest.TestCase):
    def test_T08_TA1_two_recorded_samples(self):
        got, why = ag.fetch({"herdr_json": str(HERDR / "agent-list.json")})
        self.assertIsNone(why)
        self.assertEqual({v["status"] for v in got.values()}, {"working", "idle", "blocked"})
        self.assertEqual(got["fix-dev-02"], {"status": "blocked", "pane_id": "w1:p2", "cwd": "/fixture/repo"})
        self.assertEqual(ag.parse_herdr(EMPTY), ({}, None))
        self.assertEqual(ag.fetch({"herdr_json": str(HERDR / "not-running.json")}), (None, ag.NOT_RUNNING))

    def test_T08_TA4_done_status_is_idle_new_word_unknown(self):
        # shape copied from a live `herdr agent list` (agent_status "done"), name changed; "paused" stands for a future word
        a = '{"agent": "claude", "agent_status": "%s", "cwd": "/fixture/repo", "name": "fix-dev-02", "pane_id": "w1:p2"}'
        for word, want in (("done", "idle"), ("paused", "unknown")):
            got, _ = ag.parse_herdr('{"id": "cli:agent:list", "result": {"agents": [%s]}}' % (a % word))
            self.assertEqual(got["fix-dev-02"]["status"], want)

    def test_T03_1_bg_token_is_kept_only_when_present_and_non_empty(self):
        # rows copied from a live `herdr agent list` (2026-11-21), names changed; the absent row has no `tokens` key at all
        present = {"agent": "claude", "agent_status": "done", "completion_seq": 72, "cwd": "/fixture/repo", "focused": False,
                   "interactive_ready": True, "name": "fix-dev-02", "pane_id": "w1:p2", "revision": 3, "state_change_seq": 72,
                   "tokens": {"bg": "\u23f5 1 shell"}, "workspace_id": "w1"}
        absent = {k: v for k, v in present.items() if k != "tokens"}

        def parse(**extra):
            got, why = ag.parse_herdr(json.dumps({"result": {"agents": [dict(absent, **extra)]}}))
            self.assertIsNone(why)
            return got["fix-dev-02"]
        self.assertEqual(parse(tokens=present["tokens"]), {"status": "idle", "pane_id": "w1:p2", "cwd": "/fixture/repo", "bg": "\u23f5 1 shell"})
        self.assertEqual(parse(), {"status": "idle", "pane_id": "w1:p2", "cwd": "/fixture/repo"})
        for odd in (None, [], {}, {"bg": ""}, {"bg": 3}, "x"):
            self.assertNotIn("bg", parse(tokens=odd), odd)

    def test_T08_AC7_unreadable_answers_are_a_reason(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "x.json"
            bad.write_text("garbage", encoding="utf-8")
            self.assertEqual(ag.fetch({"herdr_json": str(bad)}), (None, "herdr answered badly"))
            self.assertEqual(ag.fetch({"herdr_json": str(bad.parent / "missing.json")}), (None, "herdr file missing"))

    def test_T08_TA2_no_herdr_on_path_is_unknown_without_shell(self):
        with mock.patch.dict(os.environ, {"PATH": ""}):
            self.assertEqual(ag.fetch({}), (None, ag.NOT_RUNNING))
        with mock.patch.object(ag.subprocess, "run", return_value=mock.Mock(stdout=EMPTY, returncode=0)) as run:
            ag.fetch({})
        self.assertEqual(run.call_args[0][0], ["herdr", "agent", "list"])
        self.assertEqual(run.call_args[1]["timeout"], 5)
        self.assertFalse(run.call_args[1].get("shell"))


if __name__ == "__main__":
    unittest.main()
