"""squadtickets: ticket folder finder moved out of squadreport_tasks; no folder gives ({}, None)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bin"))
import squadreport_tasks as st  # noqa: E402
import squadtickets as sti  # noqa: E402


class FindTickets(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name).resolve()
        self.home = self.root / ".claude" / "squads" / "s" / "scopes" / "x"
        tk = self.home / "tasks"
        tk.mkdir(parents=True)
        (tk / "01-first.md").write_text("# 01: First thing\n", encoding="utf-8")
        (tk / "02-second.md").write_text("no heading\n", encoding="utf-8")
        self.c = SimpleNamespace(scope_home=str(self.home), name="x")

    def tearDown(self):
        self.td.cleanup()

    def test_a_design_file_or_a_file_without_status_and_ac_is_marked_no_ticket(self):
        tk = self.home / "tasks"
        (tk / "00-tech-design.md").write_text("# D\n\nStatus: ready\n", encoding="utf-8")
        (tk / "03-t.md").write_text("# T\n\n## AC\n- x\n", encoding="utf-8")
        (tk / "04-t.md").write_text("# T\n\nStatus: ready\n", encoding="utf-8")
        rows = {r["id"]: r for r in sti.scope_tasks(self.home, git=False)["tasks"]}
        self.assertIs(rows["00"].get("ticket"), False)
        self.assertIs(rows["02"].get("ticket"), False)  # setUp: "no heading", no Status, no ## AC
        self.assertNotIn("ticket", rows["03"])
        self.assertNotIn("ticket", rows["04"])

    def test_finds_titles_and_dir(self):
        out, d = sti.find_tickets(self.c, ["01", "02-second"])
        self.assertEqual(out, {"01": "First thing", "02": "second"})
        self.assertEqual(d, ".claude/squads/s/scopes/x/tasks")

    def test_no_tasks_folder_is_unknown(self):
        with tempfile.TemporaryDirectory() as other:
            c = SimpleNamespace(scope_home=other, name="feat")
            self.assertEqual(sti.find_tickets(c, ["01"]), ({}, None))

    def test_project_scratch_and_tickets_line_are_not_read(self):
        (self.home / "tasks" / "01-first.md").unlink()
        (self.home / "tasks" / "02-second.md").unlink()
        iss = self.root / ".scratch" / "x" / "issues"
        iss.mkdir(parents=True)
        (iss / "01-x.md").write_text("# 01: Scratch\n", encoding="utf-8")
        (self.home / "scope.md").write_text("tickets: x\n", encoding="utf-8")
        self.assertEqual(sti.find_tickets(self.c, ["01"]), ({}, None))

    def test_report_tasks_uses_the_same_function(self):
        self.assertIs(st._find_tickets, sti.find_tickets)


if __name__ == "__main__":
    unittest.main()


class ScopeTasksRule(unittest.TestCase):
    """T28: one rule (scope_tasks) over the layouts; no guess from other scopes."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name).resolve()
        self.home = self.root / ".claude" / "squads" / "s" / "scopes" / "foo"
        (self.home / "tasks").mkdir(parents=True)

    def tearDown(self):
        self.td.cleanup()

    def put(self, path, text):
        p = self.root / path if not str(path).startswith("/") else Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def run_(self):
        return sti.scope_tasks(self.home, self.root, "foo")

    def test_T28_TA1_source_order_and_fall_through(self):
        tk = self.home / "tasks"
        self.put(tk / "01.md", "# 01 Repro: what it meets\nStatus: done (Manager-confirmed; QA)\n")
        self.put(tk / "TEMPLATE.md", "# t\n")
        self.put(tk / "03-evidence" / "evidence.md", "x\n")
        r = self.run_()  # E/B: scope's own files; heading without separator
        self.assertEqual((r["source"], [t["id"] for t in r["tasks"]]), ("scope", ["01"]))
        self.assertEqual((r["tasks"][0]["title"], r["tasks"][0]["status"]), ("Repro: what it meets", "done"))
        self.assertEqual(r["tasks"][0]["where"], ".claude/squads/s/scopes/foo/tasks/01.md")
        self.assertIn("abs", r["tasks"][0])
        self.put(tk / "issues" / "01-notes.md", "# 01 Notes only\n")  # one file per number: the one with a Status line wins
        self.assertEqual((self.run_()["tasks"][0]["title"], len(self.run_()["tasks"])), ("Repro: what it meets", 1))

    def test_T28_AC14_drafts_and_plan_and_looked(self):
        self.put(self.home / "tasks" / "issues" / "01-a.md", "# 01 a\nStatus: handed in abc, x\n")
        r = self.run_()
        self.assertEqual((r["source"], r["tasks"][0]["status"]), ("scope", "handed in"))
        for f in (self.home / "tasks" / "issues").iterdir():
            f.unlink()
        self.put(self.home / "plan.md", "| id | title |\n|---|---|\n| 07 | Seven |\n")
        r = self.run_()
        self.assertEqual((r["source"], r["tasks"][0]["where"]), ("plan", "plan table, plan.md"))
        (self.home / "plan.md").unlink()
        r = self.run_()
        self.assertEqual((r["source"], r["tasks"], bool(r["looked"])), (None, [], True))

    def test_T28_TA2_no_guess_from_other_scope(self):
        self.put(self.home.parent / "bar" / "tasks" / "01-x.md", "# 01 x\n")
        c = SimpleNamespace(scope_home=str(self.home), name="foo")
        self.assertEqual(sti.find_tickets(c, ["01"]), ({}, None))

    def test_T28_TA5_status_word(self):
        for text, want in (("Status: done (x; y)", "done"), ("Status: Done", "done"), ("Status: handed in e8a, x", "handed in"),
                           ("Status: in progress", "in progress"), ("Status: ready-for-agent", "ready-for-agent"),
                           ("# t", ""), ("\n" * 30 + "Status: done", ""),
                           ("**Status:** ready", "ready"), ("**Status**: in progress", "in progress"), ("- Status: `handed in` x", "handed in"),
                           ("# t\n" + "context\n" * 19 + "**Status:** ready", "ready")):
            self.assertEqual(sti.status_of(text), want, text)

    def test_watchdog_blind_state_line_is_read_when_no_status(self):
        for text, want in (("State: ready (no Developer yet)", "ready"), ("State: handed in (5bc3126); QA next", "handed in"),
                           ("State: ready\nStatus: done", "done"), ("Status: done\nState: ready", "done"),
                           ("\n" * 30 + "State: ready", "")):
            self.assertEqual(sti.status_of(text), want, text)

    def test_T28_AC13_TA1_I_coach_and_summary_files_are_not_tasks(self):
        tk = self.home / "tasks"
        for n in ("03-x.md", "03-x.coach.md", "05-y.summary.md", "07.md"):
            self.put(tk / n, "# %s\n" % n)
        r = self.run_()
        self.assertEqual([(t["id"], t["where"].rsplit("/", 1)[1]) for t in r["tasks"]], [("03", "03-x.md"), ("07", "07.md")])

    def test_T28_TA13_TA1_H_plan_is_capped_and_iteration_plan_is_read_newest_first(self):
        self.put(self.home / "iterations" / "1.md", "| 1 | Old |\n")
        self.put(self.home / "iterations" / "2.md", "| id | t |\n|---|---|\n| 9 | Nine |\n" + "x" * (sti.TEXT_MAX * 2))
        r = self.run_()
        self.assertEqual((r["source"], r["tasks"][0]["id"], r["tasks"][0]["where"]), ("plan", "09", "plan table, 2.md"))
        self.put(self.home / "plan.md", ("| id | t |\n" + "junk\n" * (sti.TEXT_MAX // 5 + 10)) + "| 5 | Past the cap |\n")
        self.assertEqual(self.run_()["tasks"][0]["id"], "09")   # plan.md has no row inside the cap: next candidate



class SameListEverywhere(unittest.TestCase):
    """The report, the scope picker and the board panel list the same tickets (one rule: scope_tasks)."""

    def test_AC3_report_picker_and_panel_list_the_same_tickets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            home = root / ".claude" / "squads" / "s" / "scopes" / "foo"
            (home / "tasks").mkdir(parents=True)
            (home / "tasks" / "01-one.md").write_text("# 01 One\nStatus: ready-for-agent\n", encoding="utf-8")
            (home / "tasks" / "04-ticket.md").write_text("# 04 Four\n", encoding="utf-8")
            import squadboard_list
            import squadboard_tasks
            report = sorted(sti.find_tickets(SimpleNamespace(scope_home=str(home), name="foo"), [])[0])
            picker = sorted(squadboard_list._tickets(SimpleNamespace(repo_root=root), home, "", None))
            panel = sorted(t["id"] for t in squadboard_tasks.read_scope("s", "foo", home, root, 0, 0)[0])
            self.assertEqual(report, ["01", "04"])
            self.assertEqual((picker, panel), (report, report))
