"""ADR 0041: `token-coach` is the old name of `process-coach` (ticket 02): reads in overlay and skills, old-pin compose,
lint warnings, cost rollup."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from squadtest import BIN, ROOT
sys.path.insert(0, str(BIN))
import squadreport_rollup as ro  # noqa: E402
import squadrules as sr  # noqa: E402
from test_squadreport_rollup import scope_json  # noqa: E402

OLD_SHA = "c8ea7a816fd6521ec9896f3ce10102f4d6021f7a"  # 0.11.8
HAS_OLD = subprocess.run(["git", "cat-file", "-e", OLD_SHA], cwd=ROOT, capture_output=True).returncode == 0


def process(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("SQUAD_")}
    return subprocess.run([sys.executable, str(BIN / "squad-process"), *args], capture_output=True, encoding="utf-8", env=env)


class AliasTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.squad = self.tmp / "squad"
        self.home = self.tmp / "scope-a"
        self.squad.mkdir()
        self.home.mkdir()
        (self.home / "scope.md").write_text("goal:\nteam: none\nqa: full\n", encoding="utf-8")

    def overlay(self, role):
        (self.squad / "process.local.md").write_text(
            f"## add SQ-1 Coach stopgap\nroles: {role}\ntopic: iterations\nwhy: w\nupstream: local-only\nBody of the stopgap.\n",
            encoding="utf-8")

    def skill(self, roles):
        d = self.squad / "skills" / "sq-probe"
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(f"---\nname: sq-probe\ndescription: d\nsquad-roles: {roles}\nsquad-why: w\nsquad-upstream: local-only\n---\nbody\n", encoding="utf-8")

    def lint(self):
        return process("lint", "--squad-dir", str(self.squad), "--plugin-root", str(ROOT))

    def test_canon_reads_the_old_name_and_leaves_every_other_name(self):
        self.assertEqual(sr._roles("token-coach, dev, process-coach"), ["process-coach", "dev"])
        self.assertEqual(sr.canon("dev"), "dev")

    def test_an_overlay_op_and_a_skill_naming_token_coach_reach_process_coach_and_lint_is_silent(self):  # AC5
        self.overlay("token-coach")
        self.skill("token-coach")
        r = process("compose", "process-coach", "--home", str(self.home), "--squad-dir", str(self.squad), "--plugin-root", str(ROOT))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Body of the stopgap.", r.stdout)
        out = self.tmp / "out"
        r = process("skills", "token-coach", "--home", str(self.home), "--agent", "a", "--squad-dir", str(self.squad),
                    "--plugin-root", str(ROOT), "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("sq-probe", r.stdout)
        lint = self.lint()
        self.assertEqual(lint.returncode, 0, lint.stdout)
        self.assertNotIn("process-coach", lint.stdout)

    def test_lint_warns_but_exits_0_when_an_overlay_or_a_squad_skill_names_process_coach(self):  # AC11
        self.overlay("process-coach")
        self.skill("process-coach")
        lint = self.lint()
        self.assertEqual(lint.returncode, 0, lint.stdout)
        warned = [l for l in lint.stdout.splitlines() if l.startswith("warning:") and "process-coach" in l]
        self.assertEqual(len(warned), 2, lint.stdout)
        self.assertTrue(any("process.local.md" in l for l in warned) and any("sq-probe" in l for l in warned))
        # the plugin's own rules name process-coach and are not warned about
        self.assertEqual(process("lint", "--plugin-root", str(ROOT)).stdout.count("warning:"), 0)

    @unittest.skipUnless(HAS_OLD, f"{OLD_SHA[:7]} not in this clone")
    def test_compose_works_for_every_role_against_the_0_11_8_runtime(self):  # AC4
        rt = self.tmp / "rt"
        rt.mkdir()
        tar = subprocess.run(["git", "archive", "--format=tar", OLD_SHA], cwd=ROOT, capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", str(rt)], input=tar.stdout, check=True)
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        (self.home / "scope.md").write_text("goal:\nteam: ba, tech-lead, qa-white, qa-black, designer, architect\nqa: full\n", encoding="utf-8")
        for role in sr.ROLES:
            with self.subTest(role=role):
                r = process("compose", role, "--home", str(self.home), "--agent", "a", "--squad-dir", str(self.squad), "--plugin-root", str(rt))
                self.assertEqual(r.returncode, 0, r.stderr)
        r = process("compose", "process-coach", "--home", str(self.home), "--agent", "a", "--squad-dir", str(self.squad), "--plugin-root", str(rt))
        self.assertIn("ITER-7", r.stdout)


class RollupTest(unittest.TestCase):
    def test_both_coach_names_group_as_one_role_named_process_coach(self):  # R8
        def data(role):
            d = scope_json("alpha", "s", 4.0, 100)
            d["roles"] = [{"role": role, "buckets_s": {"working": 10}, "tokens": {"output": 1}, "cost_usd": 1.5}]
            return d
        a, b = ro.row_from(data("token-coach")), ro.row_from(data("process-coach"))
        self.assertEqual([r["role"] for r in a["roles"] + b["roles"]], ["process-coach", "process-coach"])
        self.assertEqual(ro.row_from(data("Token Coach"))["roles"][0]["role"], "process-coach")
        self.assertEqual(ro.row_from(data("developer"))["roles"][0]["role"], "developer")


if __name__ == "__main__":
    unittest.main()
