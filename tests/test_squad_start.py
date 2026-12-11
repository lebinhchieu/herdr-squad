"""squad-start: text in, scope or goal folder + brief + fresh Manager out."""
import io
import json
import os
import shutil
import subprocess
import sys
import signal
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

import winlaunch
import squadio
from squadtest import BIN, ROOT, clean_env, fake_herdr, load_cli

SCRIPT = BIN / "squad-start"


def run_child(cmd, env, timeout=30):
    """Run a child with UTF-8 bytes for argv and env: the parent may itself run under an ASCII locale."""
    return winlaunch.run_script(cmd[0], cmd[1:], env, utf8=True, encoding="utf-8", capture_output=True, timeout=timeout)


class StartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.squad = self.root / ".claude" / "squads" / "t"
        (self.squad / "scopes").mkdir(parents=True)
        (self.squad / "goals").mkdir()
        (self.squad / "process.md").write_text("x", encoding="utf-8")
        fake = self.root / "fakebin"
        fake.mkdir()
        fake_herdr(fake)
        self.log = self.root / "herdr.log"
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad), HERDR_LOG=str(self.log), PATH=f"{fake}{os.pathsep}{os.environ['PATH']}",
                        PYTHONDONTWRITEBYTECODE="1")  # clean_env turns the watchdog off; a test that wants it pops SQUAD_WATCHDOG

    def tearDown(self):
        self.tmp.cleanup()

    def start(self, *args):
        return run_child([str(SCRIPT), *args], env=self.env)

    def herdr(self):
        return self.log.read_text(encoding="utf-8") if self.log.exists() else ""

    def test_lone_task_creates_the_scope_folder_brief_and_a_fresh_manager(self):
        r = self.start("Fix SEC-04: remove the committed default bypass key")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual((out["kind"], out["name"], out["manager"]), ("scope", "sec04", "t-mgr-sec04"))
        self.assertEqual(set(out), {"kind", "name", "dir", "manager", "tab"})
        self.assertNotIn("board", r.stdout.replace(str(ROOT), "").lower())  # stdout stays the JSON line
        self.assertIn("squad-board --squad t --scope sec04", r.stderr)  # T03.AC12: prints the command, starts nothing
        self.assertNotIn("squad-board", self.herdr())
        sc = self.squad / "scopes" / "sec04"
        brief = (sc / "scope.md").read_text(encoding="utf-8")
        self.assertIn("Fix SEC-04: remove the committed default bypass key", brief)
        self.assertNotIn("touches", brief)  # T21.AC1: the template has no touches line
        self.assertRegex(brief, r"(?m)^goal:\s*$")
        for d in ("iterations", "tasks", "evidence", "roles"):
            self.assertTrue((sc / d).is_dir(), d)
        self.assertTrue((sc / "escalations.md").exists())
        h = self.herdr()
        self.assertIn("--label 🦀 Manager", h)
        self.assertIn(f"SCOPE_DIR={sc.as_posix()}", h)
        self.assertIn("scope.md", next(l for l in h.splitlines() if l.startswith("agent prompt")))
        self.assertIn("| t-mgr-sec04 | manager | sec04 |", (sc / "roster.md").read_text(encoding="utf-8"))

    @staticmethod
    def stop(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass  # it already left: its folder was removed

    def watchdog_pid(self, home):
        """The pid the watchdog wrote in its state file, once it has made a pass (it makes the first at once)."""
        state = home / "watchdog.state.json"
        for _ in range(100):
            if state.exists():
                try:
                    return json.loads(state.read_text(encoding="utf-8"))["pid"]
                except (ValueError, KeyError):
                    pass
            time.sleep(0.1)
        self.fail("the watchdog made no pass")

    def test_squad_start_starts_no_watchdog_for_a_scope_a_goal_or_an_in_goal_scope(self):
        self.env.pop("SQUAD_WATCHDOG")
        for text, name, extra in (("Task one", "one", ()), ("goal: Big", "big", ()), ("Tabs", "s1", ("--in-goal", "big"))):
            self.assertEqual(self.start(text, "--name", name, *extra).returncode, 0)
        time.sleep(0.5)
        for home in (self.squad / "scopes" / "one", self.squad / "goals" / "big", self.squad / "scopes" / "s1"):
            self.assertFalse((home / "watchdog.state.json").exists(), home)
            self.assertFalse((home / "watchdog.log").exists(), home)
        self.assertNotIn("--label watchdog", self.herdr())

    def watchdog_lines(self):
        return [l for l in self.herdr().splitlines() if "--label watchdog" in l or "squad-watchdog" in l]

    def test_resume_starts_the_watchdog_of_a_scope_and_of_a_goal_when_none_is_fresh(self):  # AC1
        self.env.pop("SQUAD_WATCHDOG")
        for text, base, name in (("Task one", "scopes", "one"), ("goal: Big", "goals", "big")):
            self.start(text, "--name", name)
            self.log.unlink(missing_ok=True)
            r = self.start("--resume", name)
            self.assertEqual(r.returncode, 0, r.stderr)
            home = self.squad / base / name
            lines = self.watchdog_lines()
            self.assertEqual(len(lines), 2, lines)
            self.assertIn(f"tab create --cwd {home}", lines[0])
            self.assertRegex(lines[1], rf"^pane run p-new .*squad-watchdog.* run --home .*{name} --manager t-mgr-{name}\b")
            if base == "goals":
                self.assertNotIn("--team-lead", lines[1])

    def test_resume_starts_no_watchdog_when_one_is_fresh_or_off(self):  # AC2, AC3
        self.env.pop("SQUAD_WATCHDOG")
        self.start("Task one", "--name", "one")
        home = self.squad / "scopes" / "one"
        (home / "watchdog.state.json").write_text(json.dumps({"beat": time.time()}), encoding="utf-8")
        self.log.unlink()
        self.assertEqual(self.start("--resume", "one").returncode, 0)
        self.assertEqual(self.watchdog_lines(), [])
        (home / "watchdog.state.json").unlink()
        self.env["SQUAD_WATCHDOG"] = "off"
        self.assertEqual(self.start("--resume", "one").returncode, 0)
        self.assertEqual(self.watchdog_lines(), [])

    def test_a_herdr_failure_while_starting_the_watchdog_only_warns(self):  # AC3
        self.env.pop("SQUAD_WATCHDOG")
        self.start("Task one", "--name", "one")
        f = self.root / "fakebin" / "herdr"
        head, rest = f.read_text(encoding="utf-8").split("\n", 1)
        f.write_text(head + '\n[[ "$*" == *"--label watchdog"* ]] && { echo boom >&2; exit 1; }\n' + rest, encoding="utf-8", newline="\n")
        ok = self.start("--resume", "one")  # the fallback is a detached process: stop it again
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.addCleanup(self.stop, self.watchdog_pid(self.squad / "scopes" / "one"))
        self.assertEqual(json.loads(ok.stdout)["manager"], "t-mgr-one")
        self.assertEqual(len(ok.stdout.splitlines()), 1)
        self.assertIn("watchdog tab not opened", ok.stderr)

    def test_model_flag_sets_the_managers_model_else_the_role_default_applies(self):
        self.assertEqual(self.start("Task one", "--name", "one", "--model", "opus", "--effort", "medium").returncode, 0)
        self.assertRegex(self.herdr(), r"--model opus --effort medium\b")
        self.log.unlink()
        self.assertEqual(self.start("Task two", "--name", "two").returncode, 0)
        self.assertRegex(self.herdr(), r"--model opus --effort medium\b")

    def test_the_managers_model_override_survives_a_respawn_for_a_scope_and_a_goal(self):
        for text, kind, var, flag in (("Task one", "scopes", "SCOPE_DIR", "--scope"), ("goal: Big thing", "goals", "GOAL_DIR", "--goal")):
            with self.subTest(kind=kind):
                name = "one" if kind == "scopes" else "big"
                r = self.start(text, "--name", name, "--model", "sonnet", "--effort", "low")
                self.assertEqual(r.returncode, 0, r.stderr)
                home = self.squad / kind / name
                self.assertEqual((home / "roles" / f"t-mgr-{name}.overrides").read_text(encoding="utf-8"), "model=sonnet\neffort=low\n")
                env = {**self.env, var: str(home)}
                d = run_child([str(SCRIPT.parent / "squad-respawn"), f"t-mgr-{name}", "--dry-run"], env=env)
                self.assertEqual(d.returncode, 0, d.stderr)
                self.assertRegex(d.stdout, rf"squad-spawn manager t-mgr-{name} {flag} {name} .*--model sonnet --effort low ")

    def test_name_comes_from_a_ticket_id_else_a_short_slug_and_can_be_overridden(self):
        self.assertEqual(json.loads(self.start("Regroup the settings tabs").stdout)["name"], "regroup-settings")
        self.assertEqual(json.loads(self.start("Anything", "--name", "mine").stdout)["name"], "mine")

    def test_goal_prefix_creates_a_goal_folder_and_a_goal_manager(self):
        r = self.start("goal: Rebuild the settings page", "--name", "settings")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual((out["kind"], out["name"], out["manager"]), ("goal", "settings", "t-mgr-settings"))
        g = self.squad / "goals" / "settings"
        self.assertIn("Rebuild the settings page", (g / "goal.md").read_text(encoding="utf-8"))
        self.assertNotIn("touches", (g / "goal.md").read_text(encoding="utf-8"))  # T21.AC1
        self.assertNotIn("goal:", (g / "goal.md").read_text(encoding="utf-8").splitlines()[2])  # the prefix is not part of the brief
        for p in ("shared/decisions.md", "shared/summaries", "shared/contracts", "roles", "roster.md", "escalations.md"):
            self.assertTrue((g / p).exists(), p)
        self.assertIn(f"GOAL_DIR={g.as_posix()}", self.herdr())
        self.assertNotIn("SCOPE_DIR", self.herdr())
        self.assertIn("| t-mgr-settings | manager |", (g / "roster.md").read_text(encoding="utf-8"))

    def test_in_goal_creates_only_the_scope_folder_naming_its_goal(self):
        self.start("goal: Rebuild", "--name", "g1")
        self.log.unlink()
        r = self.start("Tabs regroup", "--in-goal", "g1", "--name", "s1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex((self.squad / "scopes" / "s1" / "scope.md").read_text(encoding="utf-8"), r"(?m)^goal: g1$")
        self.assertNotIn("agent start", self.herdr())  # the goal Manager runs it, no Manager of its own
        self.assertEqual(json.loads(r.stdout)["manager"], None)

    def test_in_goal_needs_an_existing_goal(self):
        self.assertNotEqual(self.start("x", "--in-goal", "nope", "--name", "s1").returncode, 0)

    def test_name_clash_with_a_scope_a_goal_or_an_archived_one_is_refused(self):
        self.start("one", "--name", "dup")
        self.log.unlink()
        for existing in ("scopes/dup", "goals/dup", "scopes/_done/dup", "goals/_done/dup"):
            with self.subTest(existing=existing):
                p = self.squad / existing
                p.mkdir(parents=True, exist_ok=True)
                kind = ["goal: two"] if existing.startswith("scopes") else ["two"]
                r = self.start(*kind, "--name", "dup")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("already", r.stderr)
                self.assertEqual(self.herdr(), "")

    def test_touches_is_an_unknown_option_and_creates_nothing(self):
        r = self.start("x", "--name", "one", "--touches", "a")
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.squad / "scopes" / "one").exists())
        self.assertEqual(self.herdr(), "")

    def test_old_files_with_a_touches_line_still_load_and_never_stop_anything(self):
        self.start("goal: Big", "--name", "g1")
        goal = self.squad / "goals" / "g1" / "goal.md"
        goal.write_text(goal.read_text(encoding="utf-8").replace("## Scopes", "touches: wpfe\n\n## Scopes"), encoding="utf-8")
        self.start("Old", "--name", "old")
        scope = self.squad / "scopes" / "old" / "scope.md"
        scope.write_text(scope.read_text(encoding="utf-8").replace("goal:", "touches: wpfe\ngoal:", 1), encoding="utf-8")
        before = (goal.read_bytes(), scope.read_bytes())
        for args in (("second", "--in-goal", "g1", "--name", "two"), ("third", "--name", "three"), ("--resume", "old"), ("--resume", "g1")):
            with self.subTest(args=args):
                r = self.start(*args)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotRegex(r.stderr, r"(?i)touches|overlap")
        self.assertEqual((goal.read_bytes(), scope.read_bytes()), before)

    def test_a_flat_squad_is_refused_so_it_is_not_converted_by_accident(self):
        (self.squad / "scopes").rmdir()
        (self.squad / "goals").rmdir()
        (self.squad / "roster.md").write_text("| Agent |\n|---|\n", encoding="utf-8")
        r = self.start("x", "--name", "one")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("flat", r.stderr)

    def test_a_manager_name_over_32_characters_is_refused(self):
        r = self.start("x", "--name", "a" * 30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--name", r.stderr)

    def test_failed_spawn_rolls_the_new_folder_back(self):
        self.env["HERDR_ENV"] = "0"
        r = self.start("x", "--name", "one")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.squad / "scopes" / "one").exists())

    def test_resume_starts_a_new_manager_for_an_existing_scope_without_touching_its_files(self):
        self.start("Fix it", "--name", "one")
        sc = self.squad / "scopes" / "one"
        (sc / "tasks" / "T-1.md").write_text("keep me", encoding="utf-8")
        self.log.unlink()
        r = self.start("--resume", "one")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["manager"], "t-mgr-one")
        self.assertNotIn("board", json.loads(r.stdout))
        self.assertEqual((sc / "tasks" / "T-1.md").read_text(encoding="utf-8"), "keep me")
        h = self.herdr()
        self.assertIn(f"SCOPE_DIR={sc.as_posix()}", h)
        prompt = next(l for l in h.splitlines() if l.startswith("agent prompt"))
        self.assertIn("RESPAWN", prompt)
        self.assertIn("roles/t-mgr-one.notes.md", prompt)

    def test_resume_a_goal_uses_goal_dir(self):
        self.start("goal: Rebuild", "--name", "g1")
        self.log.unlink()
        r = self.start("--resume", "g1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"GOAL_DIR={(self.squad / 'goals' / 'g1').as_posix()}", self.herdr())

    def test_resume_lazy_sends_no_prompt_marks_the_manager_lazy_and_the_hook_briefs_it(self):  # AC1, AC5
        for text, base, name, var in (("Task one", "scopes", "one", "SCOPE_DIR"), ("goal: Big", "goals", "big", "GOAL_DIR")):
            self.start(text, "--name", name)
            home = self.squad / base / name
            self.log.unlink()
            r = self.start("--resume", name, "--lazy")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["manager"], f"t-mgr-{name}")
            self.assertFalse([l for l in self.herdr().splitlines() if l.startswith("agent prompt")], self.herdr())
            marker = home / "roles" / f"t-mgr-{name}.lazy"
            sid = marker.read_text(encoding="utf-8").strip()
            self.assertTrue(sid)
            env = {**self.env, "SQUAD_NAME": f"t-mgr-{name}", var: str(home)}
            hook = subprocess.run([sys.executable, str(BIN / "squad-lazy-hook")], input=json.dumps({"session_id": sid}),
                                  capture_output=True, text=True, env=env)
            ctx = json.loads(hook.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn(f"read your notes {home / 'roles' / f't-mgr-{name}.notes.md'}", ctx)
            self.assertFalse(marker.exists())

    def test_lazy_only_goes_with_resume_and_a_lazy_dry_run_shows_no_prompt(self):  # AC2, AC3
        (self.squad / "scopes" / "one").mkdir()
        for args in (("text", "--lazy"), ("text", "--in-goal", "g1", "--name", "x", "--lazy"), ("--lazy",)):
            r = self.start(*args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn("--lazy only goes with --resume", r.stderr)
        r = self.start("--resume", "one", "--lazy", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        line = next(l for l in r.stdout.splitlines() if l.startswith("would run: "))
        self.assertTrue(line.endswith("--scope one --lazy"), line)
        self.assertNotIn("--prompt", line)
        self.assertEqual(self.herdr(), "")

    def test_resume_refuses_a_scope_that_belongs_to_a_goal_unknown_names_and_extra_text(self):
        self.start("goal: Rebuild", "--name", "g1")
        self.start("Tabs", "--in-goal", "g1", "--name", "s1")
        r = self.start("--resume", "s1")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("g1", r.stderr)
        self.assertNotEqual(self.start("--resume", "nope").returncode, 0)
        self.assertNotEqual(self.start("text", "--resume", "g1").returncode, 0)

    def test_dry_run_creates_nothing(self):
        r = self.start("x", "--name", "one", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.squad / "scopes" / "one").exists())
        self.assertEqual(self.herdr(), "")
        self.assertIn("would", r.stdout)
        self.assertNotIn("board", (r.stdout + r.stderr).replace(str(ROOT), "").lower())

    def dry_lines(self, *args):
        r = self.start(*args, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.herdr(), "")
        return [l for l in r.stdout.splitlines() if l.startswith("manager ")]

    def test_dry_run_shows_the_managers_model_and_effort_with_their_source(self):
        new = ("x", "--name", "one")
        self.assertEqual(self.dry_lines(*new), ["manager model: opus (from template)", "manager effort: medium (from template)"])
        (self.squad / "settings").mkdir()
        (self.squad / "settings" / "manager.local.json").write_text('{"model": "haiku"}', encoding="utf-8")
        self.assertEqual(self.dry_lines(*new), ["manager model: haiku (from squad settings)", "manager effort: medium (from template)"])
        self.assertEqual(self.dry_lines(*new, "--model", "opus", "--effort", "low"),
                         ["manager model: opus (from flag)", "manager effort: low (from flag)"])
        self.assertEqual(self.dry_lines(*new, "--model", "opus"), ["manager model: opus (from flag)", "manager effort: medium (from template)"])
        self.assertEqual(len(self.dry_lines("goal: Big", "--name", "g")), 2)

    def test_dry_run_resolves_like_squad_spawn_overlay_beats_the_full_file_and_the_pinned_template_is_used(self):
        st = self.squad / "settings"
        st.mkdir()
        (st / "manager.json").write_text('{"model": "haiku", "effortLevel": "low"}', encoding="utf-8")
        (st / "manager.local.json").write_text('{"model": "opus"}', encoding="utf-8")
        new = ("x", "--name", "one")
        # overlay present: manager.json is ignored (squad-spawn warns), so effort comes from the template
        self.assertEqual(self.dry_lines(*new), ["manager model: opus (from squad settings)", "manager effort: medium (from template)"])
        (st / "manager.local.json").unlink()
        self.assertEqual(self.dry_lines(*new), ["manager model: haiku (from squad settings)", "manager effort: low (from squad settings)"])
        (st / "manager.json").unlink()
        # composed squad: the template is the pinned runtime's, not the running plugin's
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        sha = "a" * 40
        version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        (self.squad / "plugin.pin").write_text(f"{version} {sha}\n", encoding="utf-8")
        tpl = self.squad / "_runtime" / f"{version}-{sha[:12]}" / "templates" / "squad" / "settings"
        tpl.mkdir(parents=True)
        (tpl / "manager.json").write_text('{"model": "haiku", "effortLevel": "max"}', encoding="utf-8")
        self.assertEqual(self.dry_lines(*new), ["manager model: haiku (from template)", "manager effort: max (from template)"])

    def test_resume_dry_run_says_it_would_start_the_watchdog_and_starts_nothing(self):  # AC4
        self.env.pop("SQUAD_WATCHDOG")
        (self.squad / "scopes" / "one").mkdir()
        r = self.start("--resume", "one", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would start the watchdog unless one is alive", r.stdout.splitlines())
        self.assertEqual(self.herdr(), "")
        self.assertFalse((self.squad / "scopes" / "one" / "watchdog.state.json").exists())

    def test_resume_dry_run_shows_them_too_and_in_goal_has_no_manager_lines(self):
        (self.squad / "scopes" / "one").mkdir()
        self.assertEqual(self.dry_lines("--resume", "one", "--model", "opus"),
                         ["manager model: opus (from flag)", "manager effort: medium (from template)"])
        roles = self.squad / "scopes" / "one" / "roles"
        roles.mkdir()
        (roles / "t-mgr-one.overrides").write_text("model=opus\neffort=low\n", encoding="utf-8")
        self.assertEqual(self.dry_lines("--resume", "one"), ["manager model: opus (from recorded override)", "manager effort: low (from recorded override)"])
        self.assertEqual(self.dry_lines("--resume", "one", "--effort", "max"), ["manager model: opus (from recorded override)", "manager effort: max (from flag)"])
        self.start("Two", "--name", "two", "--model", "opus", "--effort", "low")  # keep: recorded choice is passed on
        self.log.unlink()
        r = self.start("--resume", "two")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(self.herdr(), r"--model opus --effort low\b")
        self.assertTrue((self.squad / "scopes" / "two" / "roles" / "t-mgr-two.overrides").exists())
        (self.squad / "goals" / "g1").mkdir()
        self.log.unlink()
        self.assertEqual(self.dry_lines("x", "--in-goal", "g1", "--name", "three"), [])


def run_pty(cmd, env, cwd, answers, timeout=30):
    """Run a child whose stdin is a terminal (a pty) and send it `answers`; stdout and stderr are pipes -> (rc, out, err)."""
    import pty
    master, slave = pty.openpty()
    try:
        p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        os.close(slave)
        os.write(master, "".join(a + "\n" for a in answers).encode())
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err
    finally:
        os.close(master)


@unittest.skipUnless(hasattr(os, "openpty"), "needs a pty")
class PickListTest(unittest.TestCase):
    """Without --squad, or with --resume and no name, squad-start prints a numbered list on stderr and reads a number (ticket 03)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.squads = self.root / ".claude" / "squads"
        for name in ("a", "b"):
            (self.squads / name / "scopes").mkdir(parents=True)
            (self.squads / name / "goals").mkdir()
            (self.squads / name / "process.md").write_text("x", encoding="utf-8")
        for rel, md, text in (("goals/g1", "goal.md", "# Goal: g1\n\n**Big goal**\n"), ("scopes/lone", "scope.md", "# Scope: lone\n\n**Lone task**\n\ngoal:\n"),
                              ("scopes/inside", "scope.md", "# Scope: inside\n\n**In g1**\n\ngoal: g1\n")):
            (self.squads / "b" / rel).mkdir(parents=True)
            (self.squads / "b" / rel / md).write_text(text, encoding="utf-8")
            shutil.copy(ROOT / "templates" / ("goal" if md == "goal.md" else "scope") / "roster.md", self.squads / "b" / rel / "roster.md")
        self.cwd = self.root / "src" / "deep"
        self.cwd.mkdir(parents=True)
        fake = self.root / "fakebin"
        fake.mkdir()
        fake_herdr(fake)
        self.log = self.root / "herdr.log"
        self.env = clean_env(HERDR_ENV="1", HERDR_LOG=str(self.log), PATH=f"{fake}{os.pathsep}{os.environ['PATH']}", PYTHONDONTWRITEBYTECODE="1")

    def tearDown(self):
        self.tmp.cleanup()

    def pty(self, answers, *args):
        return run_pty([sys.executable, str(SCRIPT), *args], self.env, self.cwd, answers)

    def herdr(self):
        return self.log.read_text(encoding="utf-8") if self.log.exists() else ""

    def test_two_squads_list_both_and_the_answer_picks_one_while_stdout_stays_the_json_line(self):  # AC2, AC6
        rc, out, err = self.pty(["2"], "Fix it", "--name", "pk")
        self.assertEqual(rc, 0, err)
        self.assertRegex(err, r"1  squad  a\b")
        self.assertRegex(err, r"2  squad  b\b")
        self.assertEqual(len(out.splitlines()), 1)
        self.assertEqual((json.loads(out)["manager"], json.loads(out)["name"]), ("b-mgr-pk", "pk"))
        self.assertTrue((self.squads / "b" / "scopes" / "pk").is_dir())
        self.assertFalse((self.squads / "a" / "scopes" / "pk").exists())

    def test_one_squad_or_squad_flag_shows_no_list(self):  # AC2
        rc, out, err = self.pty([], "Fix it", "--name", "one", "--squad", "a")
        self.assertEqual(rc, 0, err)
        self.assertNotRegex(err, r"\d  squad")
        self.assertTrue((self.squads / "a" / "scopes" / "one").is_dir())
        shutil.rmtree(self.squads / "a")
        rc, out, err = self.pty([], "Fix it", "--name", "two")
        self.assertEqual(rc, 0, err)
        self.assertNotRegex(err, r"\d  squad")
        self.assertTrue((self.squads / "b" / "scopes" / "two").is_dir())

    def test_resume_without_a_name_picks_the_squad_then_an_open_goal_or_lone_scope(self):  # AC3
        rc, out, err = self.pty(["2", "2"], "--resume")
        self.assertEqual(rc, 0, err)
        self.assertRegex(err, r"1  goal   g1    just now +Big goal")
        self.assertRegex(err, r"2  scope  lone  just now +Lone task")
        self.assertNotIn("inside", err.replace("In g1", ""))  # a scope inside a goal is no row
        self.assertEqual((json.loads(out)["kind"], json.loads(out)["name"]), ("scope", "lone"))
        self.assertIn(f"SCOPE_DIR={(self.squads / 'b' / 'scopes' / 'lone').as_posix()}", self.herdr())
        rc, out, err = self.pty(["1"], "--resume", "--squad", "b")
        self.assertEqual((rc, json.loads(out)["name"]), (0, "g1"), err)

    def test_stdin_not_a_terminal_q_and_bad_answers_start_nothing(self):  # AC4
        r = subprocess.run([sys.executable, str(SCRIPT), "Fix it", "--name", "nt"], env=self.env, cwd=self.cwd, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 2)
        self.assertRegex(r.stderr, r"1  squad  a\b")
        self.assertIn("give a name (see the list above)", r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.pty(["q"], "Fix it", "--name", "nt")[0], 1)
        rc, out, err = self.pty(["0", "x", "9"], "Fix it", "--name", "nt")
        self.assertEqual((rc, out), (2, ""))
        self.assertFalse(list(self.squads.glob("*/scopes/nt")))
        self.assertEqual(self.herdr(), "")

    def test_list_prints_the_squads_or_with_squad_its_homes_and_the_skill_names_it(self):  # AC1, AC7
        r = subprocess.run([sys.executable, str(SCRIPT), "--list"], env=self.env, cwd=self.cwd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([l.split()[:2] for l in r.stdout.splitlines()], [["1", "squad"], ["2", "squad"]])
        r = subprocess.run([sys.executable, str(SCRIPT), "--list", "--squad", "b"], env=self.env, cwd=self.cwd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual([l.split()[:3] for l in r.stdout.splitlines()], [["1", "goal", "g1"], ["2", "scope", "lone"]])
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        r = subprocess.run([sys.executable, str(SCRIPT), "--list"], env=self.env, cwd=outside.name, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertIn("no squad found", r.stderr)
        skill = (ROOT / "skills" / "squad-start" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("squad-start --list", skill)
        self.assertIn("squad-start --list --squad", skill)


class WorkspaceRenameTest(unittest.TestCase):
    """squad-start names the caller's herdr workspace after the goal or lone scope; failures never stop the start."""

    def setUp(self):
        StartTest.setUp(self)
        self.env["HERDR_WORKSPACE_ID"] = "wK"

    tearDown = StartTest.tearDown
    start = StartTest.start
    herdr = StartTest.herdr

    def renames(self):
        return [l for l in self.herdr().splitlines() if l.startswith("workspace rename")]

    def fake(self, extra):
        f = fake_herdr(Path(self.tmp.name) / "fakebin")
        head, _ = f.read_text(encoding="utf-8").rsplit("exit 0\n", 1)  # the script's final line
        f.write_text(head + extra + "\nexit 0\n", encoding="utf-8", newline="\n")

    def test_a_lone_scope_names_the_workspace_after_the_scope(self):
        self.assertEqual(self.start("Task one", "--name", "one").returncode, 0)
        self.assertEqual(self.renames(), ["workspace rename wK one"])

    def test_a_goal_names_the_workspace_after_the_goal(self):
        self.start("goal: Big", "--name", "g1")
        self.assertEqual(self.renames(), ["workspace rename wK g1"])

    def test_a_scope_in_a_goal_leaves_the_name_alone(self):
        self.start("goal: Big", "--name", "g1")
        self.log.unlink()
        self.start("Part", "--in-goal", "g1", "--name", "p1")
        self.assertEqual(self.renames(), [])

    def test_resume_renames_to_the_resumed_name(self):
        self.start("goal: Big", "--name", "g1")
        self.start("Task one", "--name", "one")
        self.log.unlink()
        self.start("--resume", "one")
        self.start("--resume", "g1")
        self.assertEqual(self.renames(), ["workspace rename wK one", "workspace rename wK g1"])

    def test_two_starts_in_a_row_each_rename(self):
        self.start("Task one", "--name", "one")
        self.start("Task two", "--name", "two")
        self.assertEqual(self.renames(), ["workspace rename wK one", "workspace rename wK two"])

    def test_dry_run_renames_nothing(self):
        self.start("x", "--name", "one", "--dry-run")
        self.start("x", "--name", "one")
        self.log.unlink()
        self.start("--resume", "one", "--dry-run")
        self.assertEqual(self.renames(), [])

    def test_without_a_workspace_id_nothing_is_run_and_nothing_is_said(self):
        del self.env["HERDR_WORKSPACE_ID"]
        r = self.start("x", "--name", "one")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.renames(), [])
        self.assertNotIn("workspace", r.stderr)

    def test_outside_herdr_the_rename_is_never_reached(self):
        # spawn itself needs HERDR_ENV=1, so a start outside herdr dies before the rename; the guard is in name_workspace
        self.env["HERDR_ENV"] = "0"
        self.start("x", "--name", "one")
        self.assertEqual(self.renames(), [])

    def test_a_refusing_herdr_gives_one_warning_and_the_start_goes_on(self):
        self.fake('[[ "$1 $2" == "workspace rename" ]] && { echo "no such workspace" >&2; exit 1; }')
        r = self.start("Task one", "--name", "one")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["manager"], "t-mgr-one")
        self.assertEqual(r.stderr.strip().splitlines().count("workspace not renamed: no such workspace"), 1)
        self.assertTrue((self.squad / "scopes" / "one" / "scope.md").exists())

    def test_a_failed_manager_start_does_not_rename(self):
        self.fake('[[ $1 == tab ]] && exit 1')
        r = self.start("x", "--name", "one")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.renames(), [])


class LegacyStartTest(unittest.TestCase):
    """A squad with only a process.md starts without any process-version message, and the JSON has no `process_update`."""

    def setUp(self):
        StartTest.setUp(self)

    tearDown = StartTest.tearDown
    herdr = StartTest.herdr

    def run_start(self, squad_text, *args):
        (self.squad / "process.md").write_text(squad_text, encoding="utf-8")
        return run_child([str(SCRIPT), *args], env=self.env)

    def test_no_process_version_message_and_exact_json_keys(self):
        for squad_text in ("process-version: 1\n", "# T\n", "process-version: 1.2\n", "process-version: 99\n"):
            with self.subTest(squad_text=squad_text):
                name = f"s{abs(hash(squad_text)) % 10**6}"
                r = self.run_start(squad_text, "Task", "--name", name)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(list(json.loads(r.stdout)), ["kind", "name", "dir", "manager", "tab"])
                self.assertNotIn("process update", r.stderr)
                self.assertNotIn("process version", r.stderr)


def load_squad_start():
    return load_cli("squad-start")


class PickBashTest(unittest.TestCase):
    """pick_bash is pure: which/exists are injected, so the Windows rules run on Linux."""

    GIT = "C:\\Program Files\\Git"
    ROOT = "C:\\Windows"

    def pick(self, bash, git=None, existing=()):
        mod = load_squad_start()
        which = {"bash": bash, "git": git}.get
        return mod.pick_bash(which, lambda p: p in existing, True, self.ROOT)

    def test_a_path_bash_is_taken(self):
        self.assertEqual(self.pick(self.GIT + "\\bin\\bash.exe"), self.GIT + "\\bin\\bash.exe")

    def test_the_system32_and_windowsapps_hits_are_rejected(self):
        for bad in ("C:\\Windows\\System32\\bash.exe", "c:/windows/system32/bash.exe",
                    "C:\\Users\\x\\AppData\\Local\\Microsoft\\WindowsApps\\bash.exe"):
            with self.subTest(bad=bad):
                self.assertIsNone(self.pick(bad))

    def test_the_fallback_finds_git_bash_from_each_git_exe_location(self):
        want = self.GIT + "\\bin\\bash.exe"
        for git in ("\\cmd\\git.exe", "\\bin\\git.exe", "\\mingw64\\bin\\git.exe"):
            with self.subTest(git=git):
                self.assertEqual(self.pick("C:\\Windows\\System32\\bash.exe", self.GIT + git, (want,)), want)

    def test_no_bash_anywhere_is_none(self):
        self.assertIsNone(self.pick(None))
        self.assertIsNone(self.pick(None, self.GIT + "\\cmd\\git.exe"))

    def test_off_windows_any_hit_is_taken(self):
        mod = load_squad_start()
        self.assertEqual(mod.pick_bash({"bash": "/usr/bin/bash"}.get, lambda p: False, False, ""), "/usr/bin/bash")


class LauncherTest(unittest.TestCase):
    """squad-start runs squad-spawn as [bash, <path>] and needs bash before it writes anything."""

    def setUp(self):
        StartTest.setUp(self)
        self.real_bash = squadio.pick_bash(shutil.which, os.path.exists, os.name == "nt", os.environ.get("SystemRoot", ""))
        self.argv = self.root / "bash.argv"
        stub = self.root / "fakebin" / "bash"
        if os.name == "nt":  # a bare `bash` is found only as bash.cmd/.exe here, and Windows cannot run an extensionless stub
            stub = stub.with_suffix(".cmd")
            stub.write_text('@echo off\r\nif not exist "%BASH_ARGV_LOG%" (\r\n  echo %~1>"%BASH_ARGV_LOG%"\r\n  echo %~2>>"%BASH_ARGV_LOG%"\r\n'
                            f'  echo %~3>>"%BASH_ARGV_LOG%"\r\n)\r\n"{self.real_bash}" %*\r\n', encoding="utf-8", newline="")
        else:
            stub.write_text(f'#!{self.real_bash}\n[ -e "$BASH_ARGV_LOG" ] || printf "%s\\n" "$@" > "$BASH_ARGV_LOG"\nexec {self.real_bash} "$@"\n', encoding="utf-8")
        stub.chmod(0o755)
        self.stub = stub
        self.env["BASH_ARGV_LOG"] = str(self.argv)

    tearDown = StartTest.tearDown
    start = StartTest.start
    herdr = StartTest.herdr

    def test_new_scope_and_resume_run_squad_spawn_through_bash(self):
        for args in (("Task one", "--name", "one"), ("--resume", "one")):
            with self.subTest(args=args):
                self.argv.unlink(missing_ok=True)
                r = self.start(*args)
                self.assertEqual(r.returncode, 0, r.stderr)
                lines = self.argv.read_text(encoding="utf-8").splitlines()
                self.assertEqual(lines[0], (SCRIPT.parent / "squad-spawn").as_posix())
                self.assertEqual(lines[1:3], ["manager", "t-mgr-one"])

    def test_no_bash_is_one_line_and_nothing_is_written_for_a_new_scope_and_for_resume(self):
        self.assertEqual(self.start("Task one", "--name", "one").returncode, 0)
        self.log.unlink()
        self.env.update(HERDR_WORKSPACE_ID="wK", PATH=str(self.root / "fakebin"))
        self.stub.unlink()
        for args, made in ((("Task two", "--name", "two"), "two"), (("--resume", "one"), None)):
            with self.subTest(args=args):
                r = run_child([winlaunch.python(), str(SCRIPT), *args], env=self.env)
                self.assertNotEqual(r.returncode, 0)
                lines = [l for l in r.stderr.splitlines() if not l.startswith("process update")]
                self.assertEqual(len(lines), 1, r.stderr)
                self.assertIn("bash", lines[0])
                self.assertIn("Git for Windows", lines[0])
                self.assertNotIn("Traceback", r.stderr)
                if made:
                    self.assertFalse((self.squad / "scopes" / made).exists())
                self.assertEqual(self.herdr(), "")

    def test_dry_run_needs_no_bash(self):
        self.env["PATH"] = str(self.root / "fakebin")
        self.stub.unlink()
        r = run_child([winlaunch.python(), str(SCRIPT), "x", "--name", "one", "--dry-run"],
                           env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would run: ", r.stdout)

    @unittest.skipUnless(os.name == "nt", "PowerShell and cmd cannot run a script with no extension; only Windows uses the .cmd")
    def test_the_cmd_launcher_runs_squad_start_and_keeps_a_quoted_text_whole(self):
        r = subprocess.run([str(SCRIPT) + ".cmd", "fix a & b", "--dry-run"], env=self.env,
                           capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("fix-b", r.stdout)  # the name is made from the whole text; a text split at `&` gives `fix`

    def test_a_c_locale_with_an_emoji_label_runs_clean_and_writes_utf8_lf(self):
        self.env.update(PYTHONUTF8="0", LC_ALL="C", PYTHONIOENCODING="cp1252")
        r = self.start("Fix 🦀 café", "--name", "one")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(json.loads(r.stdout)["manager"], "t-mgr-one")
        raw = (self.squad / "scopes" / "one" / "scope.md").read_bytes()
        self.assertIn("Fix 🦀 café".encode("utf-8"), raw)
        self.assertNotIn(b"\r", raw)
        self.assertEqual(self.start("--resume", "one").returncode, 0)

    def test_a_project_dir_with_a_space_and_an_emoji_works_for_new_and_resume(self):
        odd = self.root / os.fsdecode("with space 🦀".encode("utf-8"))
        odd.mkdir()
        squad = odd / ".claude" / "squads" / "t"
        shutil.copytree(self.squad, squad)
        self.env["SQUAD_DIR"] = str(squad)
        self.assertEqual(self.start("Task one", "--name", "one").returncode, 0)
        r = self.start("--resume", "one")
        self.assertEqual(r.returncode, 0, r.stderr)
        want = (squad / "scopes" / "one").as_posix().encode("utf-8", "surrogateescape").decode("utf-8")
        self.assertIn(f"SCOPE_DIR={want}", self.herdr())


class InstructionsTest(unittest.TestCase):
    def test_squad_init_scaffolds_a_composed_squad_and_never_copies_process_md(self):  # ticket 09
        text = (ROOT / "skills" / "squad-init" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("squad-process scaffold", text)
        self.assertIn("never copies `process.md`", text)
        self.assertNotIn("Copy everything from", text)

    def test_skill_confirms_the_managers_model_and_effort_before_the_run_for_start_and_resume(self):  # ticket 19
        text = (ROOT / "skills" / "squad-start" / "SKILL.md").read_text(encoding="utf-8")
        confirm = text.index("Confirm the Manager's model and effort")
        self.assertLess(confirm, text.index("6. Run:"))
        self.assertIn("also before `--resume`", text)
        self.assertIn("then do step 5a", text)
        for word in ("keep", "change model", "change effort", "`--model`", "`--effort`", "`opus`", "`max`", ".overrides"):
            self.assertIn(word, text)


class WatchdogTabTest(unittest.TestCase):
    """The watchdog runs in its own herdr tab; every herdr call is a stub, no real tab or watchdog is made (T2)."""
    TAB = (ROOT / "tests" / "fixtures" / "herdr" / "tab-create.json").read_text(encoding="utf-8")  # real capture, herdr tab create

    def setUp(self):
        self.mod = load_squad_start()
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "scopes" / "one"
        self.home.mkdir(parents=True)
        self.calls, self.popen = [], []
        self.env = {"HERDR_ENV": "1", "HERDR_WORKSPACE_ID": "w4G"}
        self.env_patch = mock.patch.dict(os.environ, self.env)
        self.env_patch.start()
        os.environ.pop("SQUAD_WATCHDOG", None)
        self.addCleanup(self.env_patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def herdr_stub(self, fail_on=None, exc=None):
        def run(cmd, **kw):
            self.calls.append((cmd, kw))
            if exc and cmd[2] == fail_on:
                raise exc
            rc = 1 if cmd[2] == fail_on else 0
            return subprocess.CompletedProcess(cmd, rc, self.TAB if cmd[2] == "create" else "{}", "boom" if rc else "")
        return mock.patch.object(self.mod.subprocess, "run", run), mock.patch.object(
            self.mod.subprocess, "Popen", lambda cmd, **kw: self.popen.append(cmd))

    def start(self, **kw):
        a, b = self.herdr_stub(**kw)
        with a, b, mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.mod.start_watchdog(self.home, "t-mgr-one")
        return err.getvalue()

    def test_a_tab_is_made_in_the_workspace_and_runs_only_the_watchdog(self):
        self.assertEqual(self.start(), "")
        (create, kw), (run, _) = self.calls
        self.assertEqual(create, ["herdr", "tab", "create", "--cwd", str(self.home), "--label", "watchdog", "--no-focus", "--workspace", "w4G"])
        self.assertLessEqual(kw["timeout"], 10)
        self.assertEqual(run[:4], ["herdr", "pane", "run", "w4G:pD"])
        if os.name == "nt":  # a PowerShell pane: `; exit` closes the tab when the watchdog ends
            self.assertRegex(run[4], r"^& '.*' '.*squad-watchdog' 'run' '--home' '.*one' '--manager' 't-mgr-one'; exit$")
        else:
            self.assertRegex(run[4], r"^exec .*squad-watchdog run --home .*one --manager t-mgr-one$")  # exec: the tab closes when it ends
        self.assertEqual(self.popen, [])

    def test_windows_types_a_powershell_command_that_exits(self):
        cmd = self.mod.pane_command(["C:\\Py thon\\python.exe", "it's", "run"], windows=True)
        self.assertEqual(cmd, "& 'C:\\Py thon\\python.exe' 'it''s' 'run'; exit")

    def test_a_failing_tab_or_run_falls_back_to_the_detached_process_with_one_warning(self):
        for step, exc in (("create", None), ("run", None), ("create", subprocess.TimeoutExpired("herdr", 10)), ("create", FileNotFoundError("herdr"))):
            self.calls.clear(), self.popen.clear()
            err = self.start(fail_on=step, exc=exc)
            self.assertEqual(len(self.popen), 1, step)
            self.assertEqual(err.count("watchdog tab not opened"), 1, err)
        self.start(fail_on="run")
        self.assertEqual(self.calls[-1][0][:3], ["herdr", "tab", "close"])  # a half-made tab is not left behind

    def test_outside_herdr_the_detached_process_runs_and_no_herdr_call_is_made(self):
        os.environ["HERDR_ENV"] = "0"
        self.assertEqual(self.start(), "")
        self.assertEqual((self.calls, len(self.popen)), ([], 1))

    def test_off_starts_nothing_and_a_live_watchdog_gets_no_second_one(self):
        os.environ["SQUAD_WATCHDOG"] = "off"
        self.start()
        del os.environ["SQUAD_WATCHDOG"]
        (self.home / "watchdog.state.json").write_text(json.dumps({"beat": time.time()}), encoding="utf-8")
        self.start()
        self.assertEqual((self.calls, self.popen), ([], []))


if __name__ == "__main__":
    unittest.main()
