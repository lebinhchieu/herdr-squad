"""squadskills and `squad-process skills`: effective set, targeting, hash, copy (scope skills-base, ticket 01)."""
import hashlib
import os
import shutil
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

    def run_lint(self):
        return subprocess.run(
            [sys.executable, str(BIN / "squad-process"), "lint", "--plugin-root", str(self.root),
             "--squad-dir", str(self.squad)], capture_output=True, encoding="utf-8")

    def lint(self):
        return sk.lint(str(self.root), str(self.squad))

    def assert_one_error(self, *needles):
        errors = self.lint()
        self.assertEqual(len(errors), 1, errors)
        for needle in needles:
            self.assertIn(needle, errors[0])

    def test_lint_description_limit_counts_bytes(self):  # 04 AC1
        self.skill(self.pset, "sq-one", description='"' + "é" * 100 + '"', extra=f"when_to_use: '{'x' * 100}'\n")
        self.assertEqual(self.lint(), [])
        self.skill(self.pset, "sq-one", description="é" * 100, extra=f"when_to_use: {'x' * 101}\n")
        self.assert_one_error("sq-one", "301 bytes")
        got = self.run_lint()  # printed and exit 1 even with no rule files
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("301 bytes", got.stdout)

    def test_lint_description_must_be_one_non_empty_line(self):  # 04 AC2
        path = self.pset / "sq-one" / "SKILL.md"
        for lines, needle in (("", "no description"), ("description:\n", "description is empty"),
                              ('description: ""\n', "description is empty"),
                              ("description: |\n  a\n", "description must be one line"),
                              ("description: a\n  b\n", "description must be one line"),
                              ("description: a\nwhen_to_use:\n", "when_to_use is empty"),
                              ("description: a\nwhen_to_use: >\n  b\n", "when_to_use must be one line")):
            with self.subTest(lines=lines):
                write(path, f"---\n{lines}squad-roles: dev\n---\nbody\n")
                self.assert_one_error("sq-one", needle)

    def test_lint_names_the_skill_for_each_check(self):  # 04 AC3
        def lean(data='{"skills": ["sq-bad"]}'):
            self.skill(self.pset, "sq-bad")
            write(self.squad / "settings" / "lean.json", data)

        folder = self.squad / "skills"
        keys = "squad-why: w\nsquad-upstream: local-only\n"
        cases = {
            "L1 frontmatter": (lambda: write(self.pset / "sq-bad" / "SKILL.md", "body\n"), "frontmatter block"),
            "L1 name": (lambda: self.skill(self.pset, "sq-bad", extra="name: sq-else\n"), "does not match"),
            "L2": (lambda: self.skill(self.pset, "sq-Bad"), "folder name"),
            "L4": (lambda: self.skill(self.pset, "sq-bad", extra="disable-model-invocation: true\n"),
                   "disable-model-invocation"),
            "L5 role": (lambda: self.skill(self.pset, "sq-bad", roles="devel"), "unknown role"),
            "L5 when": (lambda: self.skill(self.pset, "sq-bad", extra="squad-when: size = L\n"), "squad-when"),
            "L6 key": (lambda: self.skill(self.pset, "sq-bad", extra="squad-role: dev\n"), "unknown key squad-role"),
            "L6 plugin": (lambda: self.skill(self.pset, "sq-bad", extra="squad-why: w\n"), "squad copy"),
            "L6 copy": (lambda: self.skill(folder, "sq-bad", extra="squad-upstream: local-only\n"), "no squad-why"),
            "L7": (lean, "duplicate name"),
            "L7 manager": (lambda: lean('{"manager": {"skills": ["sq-bad"]}}'), "duplicate name"),
            "L10 stale": (lambda: (self.skill(self.pset, "sq-bad"),
                                   self.skill(folder, "sq-bad", extra=keys + "squad-base: 00000000\n")), "stale"),
            "L10 orphan": (lambda: self.skill(folder, "sq-bad", extra=keys + "squad-base: 00000000\n"), "orphan"),
            "L10 clash": (lambda: (self.skill(self.pset, "sq-bad"), self.skill(folder, "sq-bad", extra=keys)),
                          "clash"),
        }
        for check, (make, needle) in cases.items():
            with self.subTest(check):
                for sub in (self.pset, folder, self.squad / "settings"):
                    shutil.rmtree(sub, ignore_errors=True)
                make()
                self.assert_one_error("sq-bad" if check != "L2" else "sq-Bad", needle)

    def test_lint_writing_checks_read_prose_not_code(self):  # 04 AC5
        path = self.skill(self.pset, "sq-one") / "SKILL.md"
        head = path.read_text(encoding="utf-8")
        write(path, head + "```\nyou should\n```\n")
        self.assertEqual(self.lint(), [])
        write(path, head + "you should\n")
        self.assert_one_error("sq-one/SKILL.md:7: hedge")

    def test_a_broken_squad_entry_is_refused_by_name(self):  # 04 AC6
        self.skill(self.pset, "sq-x")
        folder = self.squad / "skills"
        write(folder / "README.md", "x\n")
        write(folder / ".keep", "")
        self.assertEqual(self.lint(), [])
        write(folder / "notes.txt", "x\n")
        write(folder / "sq-x", "a file, not the override\n")
        try:
            os.symlink(self.tmp / "nowhere", folder / "sq-gone")
        except OSError:
            pass  # no symlink privilege: the file entries still cover it
        got = self.run_lint()
        self.assertEqual(got.returncode, 1, got.stderr)
        for entry in (p.name for p in folder.iterdir() if p.name not in ("README.md", ".keep")):
            self.assertIn(f"skills/{entry}: not a skill folder", got.stdout)
        self.refused("sq-x", "not a skill folder")

    def rule(self, skill, roles="dev", body=None, rid="REV-1", extra=""):
        body = f"At the review, invoke skill `{skill}`." if body is None else body
        write(self.root / "templates" / "squad" / "process" / "review.md",
              f"## {rid} Review\nroles: {roles}\n{extra}topic: review\nskill: {skill}\n\n{body}\n")

    def test_lint_unknown_pointer_in_a_skill_file(self):  # 05 AC1
        self.rule("sq-one")
        self.skill(self.pset, "sq-one")
        write(self.pset / "sq-one" / "more.md", "ok [REV-1]\nbad [REV-98]\n")
        self.skill(self.squad / "skills", "sq-add", extra="squad-why: w\nsquad-upstream: proposed\n")
        write(self.squad / "skills" / "sq-add" / "more.md", "bad [SQ-99]\n")
        got = self.run_lint()
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("templates/squad/skills/sq-one/more.md:2: [REV-98]", got.stdout)
        self.assertIn("skills/sq-add/more.md:1: [SQ-99]", got.stdout)
        self.assertNotIn("[REV-1]", got.stdout)

    def test_lint_skill_line_of_a_rule(self):  # 05 AC2
        def errors():
            return sk.lint_pointers(str(self.root), str(self.squad))[0]

        self.skill(self.pset, "sq-one", roles="dev")
        self.rule("sq-one")
        self.assertEqual(errors(), [])
        self.rule("sq-gone")
        self.assertEqual(errors(), ["REV-1: skill: sq-gone: no such skill"])
        for roles, extra, missed in (("dev, manager", "", "manager"), ("dev", "aware: qa-whitebox\n", "qa-whitebox")):
            self.rule("sq-one", roles=roles, extra=extra)
            self.assertEqual(errors(), [f"REV-1: skill: sq-one: the skill does not reach {missed} (squad-roles: dev)"])
        self.rule("sq-one", body="Invoke the skill sq-one.")
        self.assertEqual(errors(), ["REV-1: skill: sq-one: the body does not name `sq-one`"])
        self.rule("sq-one")
        write(self.squad / "process.local.md",
              "## add SQ-1 Probe\nroles: dev\ntopic: review\nskill: sq-none\nwhy: w\nupstream: proposed\n"
              "Invoke skill `sq-none`.\n")
        got = self.run_lint()
        self.assertEqual(got.returncode, 1, got.stderr)
        self.assertIn("SQ-1: skill: sq-none: no such skill", got.stdout)

    def test_lint_warnings_print_and_exit_zero(self):  # 05 AC3
        self.rule("sq-one")
        self.skill(self.pset, "sq-one", extra="squad-when: design = yes\n")
        self.skill(self.pset, "sq-lone")
        self.skill(self.pset, "sq-dropped", roles="none")  # no warning: nothing could point at it
        got = self.run_lint()
        self.assertEqual(got.returncode, 0, got.stdout + got.stderr)
        self.assertIn("warning: REV-1: skill: sq-one: squad-when `design = yes` is narrower", got.stdout)
        self.assertIn("warning: sq-lone: no rule points at this skill", got.stdout)
        self.assertEqual(got.stdout.count("warning:"), 2, got.stdout)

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
