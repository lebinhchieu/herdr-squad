"""squadfacts: the scope row of the /squads pane on small scratch squads. The full rows are the goldens of test_squadtree."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from squadtest import BIN

sys.path.insert(0, str(BIN))
import squadfacts as F  # noqa: E402


class ScopeRow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.dir = self.root / ".claude" / "squads" / "t"
        self.home = self.dir / "scopes" / "s"
        self.home.mkdir(parents=True)

    def row(self):
        (squad,) = F.squads_of(self.root)
        return F.scope_row(squad, self.home, "open", F._ctx(squad, {"herdr_json": str(self.root / "none.json")}))

    def test_T03_task_events_feed_tasks_done_and_stuck(self):
        """A `merged` event counts its ticket as done; an open `blocked` event counts it as stuck (design s6)."""
        (self.home / "tasks").mkdir()
        for n in ("01", "02", "03"):
            (self.home / "tasks" / (n + ".md")).write_text("# %s x\nStatus: ready-for-agent\n" % n, encoding="utf-8")
        before = self.row()
        self.assertEqual((before["tasks_done"], before["stuck"], before["tasks_total"]), (0, 0, 3))
        ev = lambda n, ev: json.dumps({"v": 1, "ts": "2026-11-04T09:00:00.000Z", "task": n, "ev": ev, "by": "d", "scope": "s", "why": "x"})  # noqa: E731
        (self.dir / "task-events").mkdir()
        (self.dir / "task-events" / "s.jsonl").write_text(ev("01", "merged") + "\n" + ev("02", "blocked") + "\n", encoding="utf-8")
        row = self.row()
        self.assertEqual((row["tasks_done"], row["stuck"], row["tasks_total"]), (1, 1, 3))

    def test_T04_TA7_missing_sources_give_unknown(self):
        row = self.row()
        self.assertEqual((row["brief"], row["goal_label"], row["agents_working"], row["needs_you"]), ("", "no goal", None, None))
        for src in ("scope.md", "roster.md", "messages.jsonl", "inbox", "herdr", "tickets", "git"):
            self.assertIn(src, row["unknown"])

    def test_T04_TA7_crlf_files(self):
        (self.home / "scope.md").write_bytes(b"# Scope: s\r\n\r\n**A brief.**\r\n\r\ngoal: g1\r\n")
        row = self.row()
        self.assertEqual((row["brief"], row["goal"]), ("A brief.", "g1"))
        self.assertEqual(F.goal_scopes_table("## Scopes\r\n\r\n| A | B |\r\n|---|---|\r\n| x | y |\r\n")["rows"], [["x", "y"]])


if __name__ == "__main__":
    unittest.main()
