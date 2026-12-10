"""squadskills and `squad-process skills`: effective set, targeting, hash, copy (scope skills-base, ticket 01)."""
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from squadtest import BIN

sys.path.insert(0, str(BIN))
import squadskills as sk  # noqa: E402


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class SkillsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root, self.squad, self.home = self.tmp / "plugin", self.tmp / "squad", self.tmp / "scope-a"
        self.out = self.tmp / "out"
        self.pset = self.root / "templates" / "squad" / "skills"
        write(self.pset / "README.md", "plugin set\n")
        write(self.squad / "process.local.md", "")
        write(self.home / "scope.md", "goal:\nteam: tech-lead\nqa: full\n")

    def skill(self, folder, name, roles="dev", description="d", extra=""):
        write(folder / name / "SKILL.md",
              f"---\nname: {name}\ndescription: {description}\nsquad-roles: {roles}\n{extra}---\nbody\n")
        return folder / name

    def run_skills(self, *args, role="dev"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("SQUAD_")}
        return subprocess.run(
            [sys.executable, str(BIN / "squad-process"), "skills", role, "--home", str(self.home), "--agent", "a1",
             "--squad-dir", str(self.squad), "--plugin-root", str(self.root), "--out", str(self.out), *args],
            capture_output=True, encoding="utf-8", env=env)

    def delivered(self):
        return sorted(p.name for p in self.out.iterdir()) if self.out.exists() else []

    def test_copies_the_delivered_set_and_prints_listing_bytes(self):  # AC1, AC7
        one = self.skill(self.pset, "sq-one", description="Café rules", extra="when_to_use: now\n")
        write(one / "notes" / "extra.md", "x\n")
        write(one / "__pycache__" / "c.pyc", "x")
        self.skill(self.pset, "sq-other", roles="manager")
        dry = self.run_skills("--dry-run")
        self.assertEqual(self.delivered(), [])
        self.assertFalse(self.out.exists())
        got = self.run_skills()
        self.assertEqual(got.returncode, 0, got.stderr)
        # sq-one (6) + "Café rules" (11 bytes) + "now" (3)
        self.assertEqual(got.stdout, "sq-one\tplugin\t20\ntotal\t1\t20\n")
        self.assertEqual(dry.stdout, got.stdout)
        self.assertEqual(self.delivered(), ["sq-one"])
        self.assertEqual(sorted(p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()),
                         ["sq-one/SKILL.md", "sq-one/notes/extra.md"])

    def test_targeting(self):  # AC2
        self.skill(self.pset, "sq-list", roles="manager, dev")
        self.skill(self.pset, "sq-all", roles="all")
        self.skill(self.pset, "sq-none", roles="none")
        self.skill(self.pset, "sq-when", roles="all", extra="squad-when: design = yes\n")
        got = self.run_skills()
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(self.delivered(), ["sq-all", "sq-list"])

    def test_a_squad_add_and_a_current_override_come_from_the_squad_folder(self):  # AC3
        base = sk.skill_hash(self.skill(self.pset, "sq-one"))
        folder = self.squad / "skills"
        self.skill(folder, "sq-one", description="ours", extra=f"squad-base: {base}\n")
        self.skill(folder, "sq-add")
        got = self.run_skills()
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual([ln.split("\t")[:2] for ln in got.stdout.splitlines()[:-1]],
                         [["sq-add", "squad"], ["sq-one", "squad"]])
        self.assertIn("description: ours", (self.out / "sq-one" / "SKILL.md").read_text(encoding="utf-8"))

    def refused(self, *needles, args=(), role="dev"):
        got = self.run_skills(*args, role=role)
        self.assertEqual(got.returncode, 2, got.stdout)
        self.assertEqual(got.stdout, "")
        self.assertFalse(self.out.exists())
        for needle in needles:
            self.assertIn(needle, got.stderr)

    def test_stale_refuses(self):  # AC4, also under --dry-run and for a role the skill does not target
        base = sk.skill_hash(self.skill(self.pset, "sq-one"))
        self.skill(self.pset, "sq-fine")
        self.skill(self.squad / "skills", "sq-one", extra="squad-base: 00000000\n")
        needles = ("sq-one", "00000000", base, "squad-process upgrade --check")
        self.refused(*needles)
        self.refused(*needles, args=("--dry-run",))
        self.refused(*needles, role="manager")

    def test_clash_refuses(self):  # AC4
        self.skill(self.pset, "sq-one")
        self.skill(self.squad / "skills", "sq-one")
        self.refused("sq-one", "clash", "squad-process upgrade --check")

    def test_orphan_refuses(self):  # AC4
        self.skill(self.squad / "skills", "sq-gone", extra="squad-base: 00000000\n")
        self.refused("sq-gone", "orphan", "squad-process upgrade --check")

    def test_bad_frontmatter_refuses_with_the_reason(self):  # AC4
        self.skill(self.pset, "sq-one", roles="dev, devel")
        self.refused("sq-one", "bad frontmatter", "unknown role 'devel'")

    def test_an_unreadable_file_refuses_before_anything_is_written(self):  # AC1
        self.skill(self.pset, "sq-fine")
        link = self.skill(self.squad / "skills", "sq-x") / "gone.md"
        try:
            os.symlink(self.tmp / "nowhere", link)
        except OSError:
            self.skipTest("no symlink privilege")
        self.refused("sq-x", "gone.md", args=("--dry-run",))
        self.refused("sq-x", "gone.md")

    def test_a_plugin_root_without_the_skills_folder_delivers_nothing(self):  # AC5
        self.skill(self.squad / "skills", "sq-add")
        self.root = self.tmp / "old-plugin"
        self.root.mkdir()
        got = self.run_skills()
        self.assertEqual((got.returncode, got.stdout), (0, "total\t0\t0\n"), got.stderr)
        self.assertEqual(got.stderr.count("predates process skills"), 1)
        self.assertFalse(self.out.exists())

    def test_a_legacy_squad_gets_the_plugin_set_only(self):  # AC6
        (self.squad / "process.local.md").unlink()
        self.skill(self.pset, "sq-one")
        self.skill(self.squad / "skills", "sq-one")
        got = self.run_skills()
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout.split("\t")[:2], ["sq-one", "plugin"])
        self.assertEqual(got.stderr.count("is ignored"), 1)

    def test_skill_hash(self):  # AC9
        one = self.skill(self.pset, "sq-one")
        write(one / "a" / "b.md", "b\n")
        recipe = b""
        for rel in ("SKILL.md", "a/b.md"):
            recipe += rel.encode() + b"\n" + (one / rel).read_bytes() + b"\n"
        want = hashlib.sha256(recipe).hexdigest()[:8]
        self.assertEqual(sk.skill_hash(one), want)
        (one / "a" / "b.md").write_bytes(b"b\r\n")
        write(one / "__pycache__" / "c.pyc", "x")
        self.assertEqual(sk.skill_hash(one), want)
        self.skill(self.pset, "sq-one", roles="all")
        self.assertNotEqual(sk.skill_hash(one), want)


if __name__ == "__main__":
    unittest.main()
