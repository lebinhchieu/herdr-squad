"""squadpick: the light squad and goal/scope pick lists (start-resume 03). Names, first lines and mtimes only."""
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from squadtest import BIN

sys.path.insert(0, str(BIN))
import squadpick  # noqa: E402


class Tty(io.StringIO):
    def isatty(self):
        return True


def make_squad(root, name, scopes=(), goals=()):
    sq = Path(root) / ".claude" / "squads" / name
    for d in ("scopes", "goals"):
        (sq / d).mkdir(parents=True, exist_ok=True)
    (sq / "process.md").write_text("x", encoding="utf-8")
    for n, goal in scopes:
        d = sq / "scopes" / n
        d.mkdir(parents=True, exist_ok=True)
        (d / "scope.md").write_text(f"# Scope: {n}\n\n**Brief of {n}**\n\ngoal: {goal}\n", encoding="utf-8")
    for n in goals:
        d = sq / "goals" / n
        d.mkdir(parents=True, exist_ok=True)
        (d / "goal.md").write_text(f"# Goal: {n}\n\n**Brief of {n}**\n", encoding="utf-8")
    return sq


class PickTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_find_squads_takes_the_nearest_claude_squads_and_none_outside_a_repo(self):  # AC1
        make_squad(self.root, "a")
        make_squad(self.root, "b")
        nested = self.root / "x" / "y"
        nested.mkdir(parents=True)
        self.assertEqual([p.name for p in squadpick.find_squads(nested)], ["a", "b"])
        inner = self.root / "x"
        make_squad(inner, "c")
        self.assertEqual([p.name for p in squadpick.find_squads(nested)], ["c"])
        with tempfile.TemporaryDirectory() as bare:
            self.assertEqual(squadpick.find_squads(bare), [])

    def test_homes_lists_open_goals_and_lone_scopes_only(self):  # AC3
        sq = make_squad(self.root, "a", scopes=[("lone", ""), ("inside", "g1")], goals=["g1"])
        (sq / "scopes" / "_done" / "old").mkdir(parents=True)
        (sq / "goals" / "_done" / "oldg").mkdir(parents=True)
        rows = squadpick.homes(sq)
        self.assertEqual([(r["kind"], r["name"], r["brief"]) for r in rows],
                         [("goal", "g1", "Brief of g1"), ("scope", "lone", "Brief of lone")])
        line = squadpick.render(rows, now=rows[0]["touched"] + 7200)[0]
        self.assertRegex(line, r"^\s+1  goal   g1    2h ago +Brief of g1$")

    def test_choose_returns_the_numbered_row_and_ends_without_one(self):  # AC4
        rows = squadpick.squad_rows([make_squad(self.root, "a"), make_squad(self.root, "b")])
        err = io.StringIO()
        self.assertEqual(squadpick.choose(rows, Tty("2\n"), err)["name"], "b")
        self.assertRegex(err.getvalue(), r"1  squad  a")
        for stream, code, msg in ((io.StringIO("1\n"), 2, "give a name (see the list above)"),  # not a terminal
                                  (Tty("q\n"), 1, "nothing started"), (Tty("\n"), 1, "nothing started"),
                                  (Tty("0\nx\n9\n"), 2, "no valid answer")):
            err = io.StringIO()
            with self.assertRaises(squadpick.PickError) as cm:
                squadpick.choose(rows, stream, err)
            self.assertEqual((cm.exception.code, msg in cm.exception.msg), (code, True))
            self.assertIn("a", err.getvalue())  # the list was printed
            if code == 2 and "give" in msg:
                self.assertNotIn("q to quit", err.getvalue())  # no prompt

    def test_the_list_needs_no_subprocess_and_renders_80_scopes_fast(self):  # AC5
        src = (BIN / "squadpick.py").read_text(encoding="utf-8")
        self.assertFalse([w for w in ("subprocess", "squadboard") if w in src])
        sq = make_squad(self.root, "a", scopes=[(f"s{i:02d}", "") for i in range(80)])
        with mock.patch("subprocess.run", side_effect=RuntimeError("no subprocess")), \
                mock.patch("subprocess.Popen", side_effect=RuntimeError("no subprocess")):
            t = time.perf_counter()
            squadpick.find_squads(sq)
            lines = squadpick.render(squadpick.homes(sq))
            ms = (time.perf_counter() - t) * 1000
        self.assertEqual(len(lines), 80)
        print(f"\n80 scopes: find + homes + render in {ms:.1f} ms", file=sys.stderr)
        self.assertLess(ms, 100)


if __name__ == "__main__":
    unittest.main()
