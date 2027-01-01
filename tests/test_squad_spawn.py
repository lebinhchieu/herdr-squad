"""squad-spawn --dry-run: role defaults and session id."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import tempfile
import unittest
from pathlib import Path

import winlaunch
from squadtest import BIN, ROOT, clean_env, fake_herdr

SCRIPT = BIN / "squad-spawn"
SETTINGS = ROOT / "templates" / "squad" / "settings"
TABLE = {p.stem: (json.loads(p.read_text(encoding="utf-8"))["model"], json.loads(p.read_text(encoding="utf-8"))["effortLevel"])
         for p in sorted(SETTINGS.glob("*.json"))}
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


class SpawnDryRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.squad = Path(self.tmp.name) / ".claude" / "squads" / "t"
        self.squad.mkdir(parents=True)
        (self.squad / "process.md").write_text("x", encoding="utf-8")
        (self.squad / "scope.md").write_text("team: none\n", encoding="utf-8")  # a decided team: a non-Manager compose of an undecided home exits 2
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad))

    def tearDown(self):
        self.tmp.cleanup()

    def spawn(self, role, *args):
        r = winlaunch.run_script(SCRIPT, [role, "x", "--dry-run", *args], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_role_defaults_match_the_table(self):
        for role, (model, effort) in TABLE.items():
            with self.subTest(role=role):
                self.assertRegex(self.spawn(role), rf"--model {model} --effort {effort}\b")

    def test_warns_once_on_stderr_when_a_non_manager_role_has_no_prompt(self):
        for role in ("dev", "process-coach", "qa-whitebox"):
            with self.subTest(role=role):
                r = winlaunch.run_script(SCRIPT, [role, "x", "--dry-run"], env=self.env, text=True, capture_output=True, timeout=10)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stderr.count("without --prompt"), 1, r.stderr)
                self.assertNotIn("without --prompt", r.stdout)

    def test_no_warning_for_a_manager_or_when_prompt_is_given(self):
        for role, args in (("manager", []), ("dev", ["--prompt", "go"]), ("process-coach", ["--prompt", "go"])):
            with self.subTest(role=role, args=args):
                r = winlaunch.run_script(SCRIPT, [role, "x", "--dry-run", *args], env=self.env, text=True, capture_output=True, timeout=10)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotIn("without --prompt", r.stderr)

    def test_flags_override_role_defaults(self):
        self.assertRegex(self.spawn("dev", "--model", "opus", "--effort", "high"), r"--model opus --effort high\b")

    def _squad_settings(self, role, data):
        (self.squad / "settings").mkdir(exist_ok=True)
        (self.squad / "settings" / f"{role}.json").write_text(json.dumps(data), encoding="utf-8")

    def _spawn_any(self, *args):
        return winlaunch.run_script(SCRIPT, ["dev", "x", "--dry-run", *args], env=self.env,
                              text=True, encoding="utf-8", capture_output=True, timeout=10)

    def test_squad_settings_override_the_template(self):
        self._squad_settings("dev", {"model": "haiku", "effortLevel": "low"})
        self.assertRegex(self.spawn("dev"), r"--model haiku --effort low\b")

    def test_flag_beats_squad_and_template(self):
        self._squad_settings("dev", {"model": "haiku", "effortLevel": "low"})
        self.assertRegex(self.spawn("dev", "--model", "opus", "--effort", "max"), r"--model opus --effort max\b")

    def test_squad_file_lacking_a_key_falls_back_to_the_template_silently(self):
        self._squad_settings("dev", {"permissions": {}, "model": "haiku"})
        r = self._spawn_any("--prompt", "go")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, rf"--model haiku --effort {TABLE['dev'][1]}\b")
        # only the old-layout warning (ticket 08), no missing-key warning
        self.assertEqual(r.stderr.count("warning:"), 1)
        self.assertIn("full settings file", r.stderr)

    def test_a_key_in_neither_file_warns_and_passes_no_flag(self):
        tpl = Path(self.tmp.name) / "plugin"
        shutil.copytree(SCRIPT.parent.parent, tpl, ignore=shutil.ignore_patterns(".git", ".worktrees", ".scratch", "tests"))
        (tpl / "templates/squad/settings/dev.json").write_text('{"model": "sonnet"}', encoding="utf-8")
        r = winlaunch.run_script(tpl / "bin/squad-spawn", ["dev", "x", "--dry-run"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("warning: no effortLevel for dev in", r.stderr)
        self.assertIn("runs on Claude Code's default", r.stderr)
        self.assertIn("--model sonnet", r.stdout)
        self.assertNotIn("--effort", r.stdout)

    def test_a_bad_settings_value_is_refused(self):
        for bad in ({"model": ["x"]}, {"model": "--x"}, {"effortLevel": "a; touch pwned"}, {"effortLevel": 3}):
            with self.subTest(bad=bad):
                self._squad_settings("dev", bad)
                r = self._spawn_any()
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertNotIn("would run: herdr agent start", r.stdout)

    def test_an_unparsable_settings_file_is_refused(self):
        (self.squad / "settings").mkdir()
        (self.squad / "settings" / "dev.json").write_text("{not json", encoding="utf-8")
        r = self._spawn_any()
        self.assertEqual(r.returncode, 2)
        self.assertIn("cannot read", r.stderr)

    def test_dry_run_passes_a_session_id_and_plans_the_roster_write(self):
        out = self.spawn("dev")
        self.assertRegex(out, rf"--session-id {UUID}\b")
        self.assertRegex(out, rf"--set-session x {UUID}")

    def test_spawn_records_the_same_session_id_in_roster(self):
        bin_dir = Path(self.tmp.name) / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        log = Path(self.tmp.name) / "herdr.log"
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(log))
        (self.squad / "roster.md").write_text(
            "| Agent | Role | Scope | Owns | Status |\n|---|---|---|---|---|\n| manager | Manager | all | x | live |\n", encoding="utf-8")
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        passed = re.search(rf"--session-id ({UUID})", log.read_text(encoding="utf-8")).group(1)
        self.assertIn(f"| dev-1 | dev | s |  | live | {passed} |", (self.squad / "roster.md").read_text(encoding="utf-8"))
        self.assertIn(passed, r.stdout)

    def test_a_real_spawn_logs_one_spawn_event_but_a_respawn_and_a_dry_run_log_none(self):
        self._fake_herdr(live="")
        events = self.squad / "usage-events.jsonl"
        run = lambda *a: winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", *a], env=self.env,
                                              text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(run("--dry-run").returncode, 0)
        self.assertFalse(events.exists())
        self.assertEqual(run().returncode, 0)
        [ev] = [json.loads(l) for l in events.read_text(encoding="utf-8").splitlines()]
        self.assertEqual((ev["rule"], ev["agent"], ev["role"], ev["scope"]), ("spawn", "dev-1", "dev", "s"))
        self.assertRegex(ev["session"], UUID)
        events.unlink()
        self.env["SQUAD_RESPAWN"] = "1"   # squad-respawn already logged `respawn`
        self.assertEqual(run().returncode, 0)
        self.assertFalse(events.exists())

    def _fake_herdr(self, live):
        bin_dir = Path(self.tmp.name) / "bin"
        bin_dir.mkdir(exist_ok=True)
        fake_herdr(bin_dir)
        self.log = Path(self.tmp.name) / "herdr.log"
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(self.log), LIVE=live)
        (self.squad / "roster.md").write_text(
            "| Agent | Role | Scope | Owns | Status |\n|---|---|---|---|---|\n", encoding="utf-8")

    def _spawn_with_status(self, status, after_keys, *extra):
        self._fake_herdr(live="")
        self.env.update(AGENT_STATUS=status, SQUAD_SPAWN_START_WAIT="1", SQUAD_SPAWN_POLL="0.05")
        if after_keys:
            self.env["AGENT_STATUS_AFTER_KEYS"] = after_keys
        return winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--prompt", "go", *extra], env=self.env,
                                    text=True, encoding="utf-8", capture_output=True, timeout=20)

    def test_first_prompt_working_at_once_sends_no_enter(self):
        r = self._spawn_with_status("working", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("send-keys", self.log.read_text(encoding="utf-8"))
        self.assertNotIn("did not start", r.stderr)

    def test_first_prompt_idle_gets_two_enters_then_works(self):  # AC2
        self.env["KEYS_NEEDED"] = "2"
        r = self._spawn_with_status("idle", "working")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("agent send-keys dev-1 Enter"), 2)
        self.assertNotIn("did not start", r.stderr)
        self.assertIs(json.loads(r.stdout)["started"], True)

    def test_first_prompt_never_working_warns_and_marks_unsent(self):  # AC3
        self.env["SQUAD_NAME"] = "tl-1"
        r = self._spawn_with_status("idle", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("agent send-keys dev-1 Enter"), 3)
        self.assertEqual(r.stderr.count("warning: dev-1 did not start on its first prompt; send it a message"), 1)
        out = json.loads(r.stdout)
        self.assertEqual(out["status"], "ready")
        self.assertIs(out["started"], False)
        marker = self.squad / "roles" / "dev-1.unsent"
        self.assertEqual(marker.read_text(encoding="utf-8").splitlines()[0], "tl-1")
        self.assertTrue(marker.read_text(encoding="utf-8").splitlines()[1].startswith("go "))  # the prompt the watchdog looks for
        self.env["AGENT_STATUS"] = "working"  # a later spawn of that name removes the marker
        self.log.write_text("", encoding="utf-8")  # the stub sees the first agent as gone
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--prompt", "go"], env=self.env,
                                 text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(marker.exists(), r.stderr)
        self.assertIs(json.loads(r.stdout)["started"], True)

    def test_busy_pane_fallback_types_a_command_a_powershell_pane_can_read(self):
        r"""0.11.6: `printf %q` typed `Guardian\ -\ Learn` and `project\,local` into a PowerShell pane, which split the path."""
        self.env.update(BUSY_START="1", PANE_TITLE="C:/Program Files/PowerShell/pwsh.exe")
        r = self._spawn_with_status("idle", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        [typed] = [l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("pane run p-new ")]
        self.assertIn("'project,local'", typed)
        self.assertNotRegex(typed, r"\\[ ,]")   # no backslash escapes

    def test_working_from_another_message_is_not_a_start(self):
        """The gap of 0.11.3: a cross-session message makes the agent `working` while its prompt is only typed."""
        self.env.update(SQUAD_NAME="tl-1", CLAUDE_CONFIG_DIR=str(Path(self.tmp.name) / "cfg"),
                        TRANSCRIPT_TEXT='{"type":"user","message":{"content":"DECISION 01: use the old form"}}')
        r = self._spawn_with_status("working", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("agent send-keys dev-1 Enter"), 3)
        self.assertIs(json.loads(r.stdout)["started"], False)
        self.assertTrue((self.squad / "roles" / "dev-1.unsent").exists())

    def test_prompt_waits_for_interactive_ready(self):  # AC1
        self.env.update(READY_AFTER_GETS="3", SQUAD_SPAWN_READY_WAIT="5")
        r = self._spawn_with_status("working", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = self.log.read_text(encoding="utf-8").splitlines()
        before = lines[:next(i for i, l in enumerate(lines) if l.startswith("agent prompt dev-1 go"))]
        self.assertGreaterEqual(before.count("agent get dev-1"), 3, lines)

    def test_a_blocked_agent_gets_nothing_typed_and_a_marker(self):  # AC3
        self.env["SQUAD_NAME"] = "tl-1"
        r = self._spawn_with_status("blocked", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        log = self.log.read_text(encoding="utf-8")
        self.assertNotIn("send-keys", log)
        self.assertNotIn("agent prompt", log)
        self.assertIn("first prompt was not typed", r.stderr)
        self.assertIs(json.loads(r.stdout)["started"], False)
        lines = (self.squad / "roles" / "dev-1.unsent").read_text(encoding="utf-8").splitlines()
        self.assertEqual((lines[0], lines[-1], len(lines)), ("tl-1", "notyped", 3))

    def test_a_failed_start_with_the_agent_found_still_sends_the_prompt_once(self):  # AC2
        self.env["START_FAIL"] = "agent_not_ready"
        r = self._spawn_with_status("working", "")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("agent prompt dev-1 go"), 1)
        self.assertTrue(json.loads(r.stdout)["session"])

    def test_a_failed_start_with_no_agent_exits_1_and_says_no_prompt_was_sent(self):  # AC4
        self._fake_herdr(live="")
        self.env.update(START_FAIL="agent_not_ready")
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--prompt", "go"], env=self.env,
                                 text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("first prompt was not sent", r.stderr)
        self.assertNotIn("agent prompt", self.log.read_text(encoding="utf-8"))

    def test_no_prompt_means_no_status_wait(self):
        self._fake_herdr(live="")
        self.env.update(AGENT_STATUS="idle", SQUAD_SPAWN_START_WAIT="1")
        r = winlaunch.run_script(SCRIPT, ["manager", "m", "--scope", "s"], env=self.env,
                                 text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertNotIn("send-keys", self.log.read_text(encoding="utf-8"))
        self.assertNotIn("did not start", r.stderr)
        self.assertIsNone(json.loads(r.stdout)["started"])

    def test_lazy_writes_the_marker_and_sends_nothing_not_even_a_wait(self):  # AC2, AC3, AC6
        self._fake_herdr(live="")
        self.env.update(AGENT_STATUS="idle", SQUAD_SPAWN_START_WAIT="600")  # a wait would hang past the timeout
        marker = self.squad / "roles" / "dev-1.lazy"
        run = lambda *a: winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", *a], env=self.env,
                                              text=True, encoding="utf-8", capture_output=True, timeout=20)
        r = run("--lazy", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, rf"would write {re.escape(str(marker))} \({UUID}\)")
        self.assertFalse(marker.exists())
        r = run("--lazy")
        self.assertEqual(r.returncode, 0, r.stderr)
        sid = json.loads(r.stdout)["session"]
        self.assertEqual(marker.read_bytes(), sid.encode() + b"\n")  # one line, no CRLF
        self.assertIn(sid, (self.squad / "roster.md").read_text(encoding="utf-8"))
        log = self.log.read_text(encoding="utf-8")
        self.assertNotIn("agent prompt", log)
        self.assertNotIn("send-keys", log)
        self.assertNotIn("without --prompt", r.stderr)
        self.assertNotIn("did not start", r.stderr)

    def test_a_plain_spawn_removes_a_stale_lazy_marker(self):  # AC3
        self._fake_herdr(live="")
        marker = self.squad / "roles" / "dev-1.lazy"
        marker.parent.mkdir(exist_ok=True)
        marker.write_text("old-sid\n", encoding="utf-8")
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--prompt", "go"], env=self.env,
                                 text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(marker.exists())

    def test_lazy_with_prompt_or_task_exits_2_and_starts_nothing(self):  # AC2
        self._fake_herdr(live="")
        for extra in (["--prompt", "go"], ["--task", "1"]):
            r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--lazy", *extra], env=self.env,
                                     text=True, encoding="utf-8", capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 2, r.stderr)
        self.assertFalse(self.log.exists() and self.log.read_text(encoding="utf-8").strip())

    def test_refuses_a_name_that_is_already_live_in_another_squad(self):
        self._fake_herdr(live="bill-ba-invoices")
        r = winlaunch.run_script(SCRIPT, ["ba", "bill-ba-invoices"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("already live", r.stderr)
        self.assertNotIn("tab create", self.log.read_text(encoding="utf-8"))

    def test_spawns_when_the_name_is_free(self):
        self._fake_herdr(live="other-name")
        r = winlaunch.run_script(SCRIPT, ["ba", "bill-ba-invoices"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_new_tab_is_created_in_the_callers_workspace(self):
        self._fake_herdr(live="")
        self.env.update(HERDR_WORKSPACE_ID="wK")
        r = winlaunch.run_script(SCRIPT, ["ba", "bill-ba-invoices"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        tab_create = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("tab create"))
        self.assertIn("--workspace wK", tab_create)

    def _real_spawn(self, *args, name="dev-1"):
        self._fake_herdr(live="")
        return winlaunch.run_script(SCRIPT, ["dev", name, "--scope", "s", *args], env=self.env,
                              text=True, encoding="utf-8", capture_output=True, timeout=10)

    def _respawn_dry(self, name="dev-1"):
        r = winlaunch.run_script(SCRIPT.parent / "squad-respawn", [name, "--dry-run"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        return r

    # --- ticket 24: a legacy squad (process.md, no process.local.md) gets the running plugin's rules attached
    def test_legacy_dry_run_has_the_rules_flag_and_the_running_plugin(self):
        r = self.spawn("dev", "--scope", "s", "--prompt", "Task 1.")
        rules = self.squad / "roles" / "x.rules.md"
        self.assertIn(f"--append-system-prompt-file {rules}", r)
        self.assertIn(f"--plugin-dir {SCRIPT.parent.parent}", r)  # lean start: the user-level install is not read
        self.assertFalse(rules.exists())  # dry run writes nothing

    def test_legacy_dry_run_prints_the_warning_once(self):
        r = self._spawn_any("--scope", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.count("legacy squad: plugin rules attached, local process.md edits not applied; "
                                        "new squads: squad-process scaffold (or /squad:squad-init)"), 1)

    def test_legacy_real_spawn_writes_the_composed_rules_and_attaches_them(self):
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        rules = self.squad / "roles" / "dev-1.rules.md"
        self.assertTrue(rules.read_text(encoding="utf-8").startswith("# Your process rules"))
        start = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("agent start"))
        self.assertIn(f"--append-system-prompt-file {rules}", start)
        self.assertEqual(r.stderr.count("legacy squad: plugin rules attached"), 1)
        tab = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("tab create"))
        self.assertNotIn("SQUAD_PLUGIN_DIR", tab)

    def test_legacy_first_prompt_says_the_rules_are_attached(self):
        self.assertEqual(self._real_spawn().returncode, 0)
        # Without --prompt nothing is sent in legacy mode; with one, the sentence follows it.
        self.log.write_text("", encoding="utf-8")
        (self.squad / "roster.md").write_text("| Agent | Role | Scope | Owns | Status |\n|---|---|---|---|---|\n", encoding="utf-8")
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-2", "--scope", "s", "--prompt", "Task 1."], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        prompt = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("agent prompt"))
        self.assertIn("Task 1. Your process rules are attached to this session", prompt)

    # --- lean start: no user-level plugins, skills or agent types; playwright-cli and claude-accounts kept
    def _user_skills(self, *names):
        cfg = Path(self.tmp.name) / "cfg"
        for n in names:
            (cfg / "skills" / n).mkdir(parents=True)
            (cfg / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\n---\n", encoding="utf-8")
        self.env["CLAUDE_CONFIG_DIR"] = str(cfg)

    def _start_line(self):
        return next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("agent start"))

    def test_lean_dry_run_drops_the_user_source_and_adds_the_kept_skills_dir(self):
        out = self.spawn("dev", "--scope", "s")
        lean = self.squad / "roles" / "_lean" / "others"
        self.assertIn("--setting-sources project,local", out)
        self.assertIn(f"--add-dir {lean}", out)
        self.assertFalse(lean.exists())  # dry run writes nothing

    def test_lean_real_spawn_copies_only_the_two_kept_skills(self):
        self._user_skills("playwright-cli", "claude-accounts", "frontend-design")
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        skills = self.squad / "roles" / "_lean" / "others" / ".claude" / "skills"
        self.assertEqual(sorted(p.name for p in skills.iterdir()), ["claude-accounts", "playwright-cli"])
        self.assertTrue((skills / "playwright-cli" / "SKILL.md").is_file())
        start = self._start_line()
        self.assertIn("--setting-sources project,local", start)
        self.assertIn(f"--add-dir {skills.parent.parent}", start)
        self.assertIn("--settings", start)  # the role's own settings file still goes with it

    def test_lean_real_spawn_skips_a_kept_skill_the_user_lacks_without_noise(self):
        self._user_skills("playwright-cli")
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([p.name for p in (self.squad / "roles" / "_lean" / "others" / ".claude" / "skills").iterdir()], ["playwright-cli"])
        self.assertNotIn("kept skill", r.stderr)

    def test_lean_legacy_spawn_gets_the_running_plugin_by_flag_but_no_env(self):
        # the user-level source is gone, so an installed squad plugin would vanish: --plugin-dir carries it
        self.assertEqual(self._real_spawn().returncode, 0)
        self.assertIn(f"--plugin-dir {SCRIPT.parent.parent}", self._start_line())
        tab = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("tab create"))
        self.assertNotIn("SQUAD_PLUGIN_DIR", tab)

    def test_lean_settings_file_merges_the_users_hooks_permissions_env_but_not_plugins(self):
        self._user_skills("playwright-cli")
        user = {"enabledPlugins": {"x@y": True}, "extraKnownMarketplaces": {"m": {}}, "env": {"PROBE": "1"}, "model": "opus",
                "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]},
                                         {"matcher": "*", "hooks": [{"type": "command", "command": "probe-hook"}]}]},
                "permissions": {"allow": ["Bash(rtk:*)", "Bash(git status:*)"]}}
        (Path(self.env["CLAUDE_CONFIG_DIR"]) / "settings.json").write_text(json.dumps(user), encoding="utf-8")
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        merged = self.squad / "roles" / "dev-1.lean-settings.json"
        self.assertIn(f"--settings {merged}", self._start_line())
        m = json.loads(merged.read_text(encoding="utf-8"))
        self.assertNotIn("enabledPlugins", m)
        self.assertNotIn("extraKnownMarketplaces", m)
        self.assertEqual(m["env"], {"PROBE": "1"})
        # tmp-scratch 05: rtk rewrites a command after auto mode reviewed it, so it is dropped; other hooks stay
        self.assertEqual(m["hooks"], {"PreToolUse": [user["hooks"]["PreToolUse"][1]]})
        self.assertEqual(m["model"], TABLE["dev"][0])  # the role's own scalar wins over the user's
        allow = m["permissions"]["allow"]
        self.assertEqual(allow.count("Bash(git status:*)"), 1)  # joined without a duplicate
        self.assertIn("Bash(rtk:*)", allow)
        self.assertIn("Bash(git diff:*)", allow)  # from the role's template
        self.assertIn("Bash(git push:*)", m["permissions"]["ask"])
        self.assertNotIn("Bash(git push:*)", m["permissions"]["deny"])

    def test_real_spawn_gives_the_agent_its_scratch_dir_and_pins_claudes_task_dir(self):
        # tmp-scratch 01: mktemp in the agent lands in its own dir; Claude Code's task dir stays where herdr-bg looks
        self.env.pop("CLAUDE_CODE_TMPDIR", None)
        self.env["TMPDIR"] = "/tmp"
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        scratch = Path(self.env["SQUAD_TMP_ROOT"]) / "dev-1"
        self.assertTrue(scratch.is_dir())
        if os.name != "nt":
            self.assertEqual(scratch.stat().st_mode & 0o777, 0o700)
        tab = next(l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("tab create"))
        for kv in (f"TMPDIR={scratch}", f"SQUAD_TMP={scratch}", "CLAUDE_CODE_TMPDIR=/tmp"):
            self.assertIn(kv, tab)

    def test_lean_settings_skips_an_unparsable_user_file_with_one_warning(self):
        self._user_skills("playwright-cli")
        (Path(self.env["CLAUDE_CONFIG_DIR"]) / "settings.json").write_text("{nope", encoding="utf-8")
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.count("is not usable JSON"), 1)
        self.assertIn("templates/squad/settings/dev.json", self._start_line().replace("\\", "/"))

    def test_user_config_env_restores_the_old_start(self):
        self.env["SQUAD_SPAWN_USER_CONFIG"] = "1"
        self.assertEqual(self._real_spawn().returncode, 0)
        start = self._start_line()
        for flag in ("--setting-sources", "--add-dir", "--plugin-dir"):
            self.assertNotIn(flag, start)
        self.assertNotIn("lean-settings", start)
        self.assertFalse((self.squad / "roles" / "dev-1.skills").exists())
        self.assertNotIn("--strict-mcp-config", start)
        self.assertFalse((self.squad / "roles" / "_lean").exists())

    # --- settings/lean.json: what the lean start keeps (skills, plugins, mcp)
    def _lean_json(self, data):
        (self.squad / "settings").mkdir(exist_ok=True)
        (self.squad / "settings" / "lean.json").write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def _cfg(self, **files):
        cfg = Path(self.tmp.name) / "cfg"
        (cfg / "skills").mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (cfg / name).write_text(json.dumps(data), encoding="utf-8")
        self.env["CLAUDE_CONFIG_DIR"] = str(cfg)
        return cfg

    def test_lean_without_a_lean_json_defaults_to_no_mcp_servers(self):
        self._cfg()  # no user settings.json: --settings stays the template file
        out = self.spawn("dev", "--model", "m", "--effort", "low").replace("\\", "/")
        flags = out.split(" -- ", 1)[1].strip()
        sq, root = str(self.squad).replace("\\", "/"), str(ROOT).replace("\\", "/")
        want = (f"--agent squad:dev --name x --session-id <S> --permission-mode auto --settings {root}/templates/squad/settings/dev.json "
                f"--model m --effort low --setting-sources project,local --add-dir {sq}/roles/_lean/others "
                f"--strict-mcp-config --mcp-config {sq}/roles/_lean/others.mcp.json --plugin-dir {root} --append-system-prompt-file {sq}/roles/x.rules.md")
        self.assertEqual(re.sub(UUID, "<S>", flags), want)
        r = self._real_spawn()  # a real start writes the empty server list
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads((self.squad / "roles" / "_lean" / "others.mcp.json").read_text(encoding="utf-8")), {"mcpServers": {}})

    def test_lean_json_keeps_exactly_the_listed_skills_and_warns_once_for_an_unknown_one(self):
        self._user_skills("playwright-cli", "claude-accounts", "frontend-design")
        self._lean_json({"skills": ["frontend-design", "nope", "claude-accounts", "nope"]})
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        skills = self.squad / "roles" / "_lean" / "others" / ".claude" / "skills"
        self.assertEqual(sorted(p.name for p in skills.iterdir()), ["claude-accounts", "frontend-design"])
        self.assertEqual(r.stderr.count("skill 'nope' not found"), 1, r.stderr)
        self.assertIn("--strict-mcp-config", self._start_line())  # no mcp key: strict with no servers

    def test_a_bad_lean_json_refuses_before_any_file_or_herdr_call(self):
        for bad in ("{nope", "[]", '{"skills": "playwright-cli"}', '{"mcp": [1]}', '{"plugins": ["../x"]}', '{"claude_md": "yes"}',
                    '{"connectors": ["a\\nb"]}', '{"manager": []}', '{"manager": {"mcp": "a"}}',
                    '{"open_tools": ["x"]}', '{"manager": {"open_tools": {"Microsoft 365": ["*"]}}}'):
            with self.subTest(bad=bad):
                self._lean_json(bad)
                r = self._real_spawn()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("lean.json", r.stderr)
                self.assertFalse((self.squad / "roles").exists())
                self.assertNotIn("tab create", self.log.read_text(encoding="utf-8") if self.log.exists() else "")
                dry = self._spawn_any()
                self.assertEqual(dry.returncode, 2)  # a dry run refuses too

    def test_lean_start_keeps_the_users_claude_md_unless_lean_json_says_false(self):
        flag = "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1"
        (self._cfg() / "CLAUDE.md").write_text("my rules\n", encoding="utf-8")
        copy = self.squad / "roles" / "_lean" / "others" / "CLAUDE.md"
        self.assertEqual(self._real_spawn().returncode, 0)
        self.assertEqual(copy.read_text(encoding="utf-8"), "my rules\n")
        self.assertIn(flag, self.log.read_text(encoding="utf-8"))
        self.log.unlink()
        self._lean_json({"claude_md": False})
        self.assertEqual(self._real_spawn().returncode, 0)
        self.assertFalse(copy.exists())  # a respawn drops the old copy
        self.assertNotIn(flag, self.log.read_text(encoding="utf-8"))

    def test_user_config_env_does_not_read_lean_json(self):
        self._lean_json("{nope")
        self.env["SQUAD_SPAWN_USER_CONFIG"] = "1"
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("--setting-sources", self._start_line())

    def test_lean_json_plugins_come_back_only_when_the_user_enabled_them(self):
        self._cfg(**{"settings.json": {"enabledPlugins": {"reply-style@m": True, "off@m": False, "other@m": True}}})
        self._lean_json({"plugins": ["reply-style", "off", "nope", "squad@x", "nope"]})
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        merged = json.loads((self.squad / "roles" / "dev-1.lean-settings.json").read_text(encoding="utf-8"))
        self.assertEqual(merged["enabledPlugins"], {"reply-style@m": True})
        self.assertEqual(r.stderr.count("plugin 'nope'"), 1, r.stderr)
        self.assertEqual(r.stderr.count("plugin 'off'"), 1, r.stderr)
        self.assertEqual(r.stderr.count("plugin 'squad@x' skipped"), 1, r.stderr)

    def test_lean_json_mcp_restricts_the_role_to_the_listed_servers(self):
        cfg = self._cfg(**{".claude.json": {"mcpServers": {"a": {"type": "http", "url": "https://a"}, "b": {"command": "b"}}}})
        self._lean_json({"mcp": ["a", "zzz"]})
        dry = self.spawn("dev", "--scope", "s")  # a dry run prints the flags and writes nothing
        mcp = self.squad / "roles" / "_lean" / "others.mcp.json"
        self.assertIn(f"--strict-mcp-config --mcp-config {mcp}", dry)
        self.assertFalse(mcp.exists())
        r = self._real_spawn()
        self.assertEqual(r.returncode, 0, r.stderr)
        file = mcp
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"mcpServers": {"a": {"type": "http", "url": "https://a"}}})
        self.assertEqual(r.stderr.count("MCP server 'zzz' not found"), 1, r.stderr)
        self.assertIn(f"--strict-mcp-config --mcp-config {file}", self._start_line())
        if os.name != "nt":
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self._lean_json({"mcp": []})  # a present, empty key still restricts: nothing loads
        self.assertEqual(self._real_spawn(name="dev-2").returncode, 0)
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"mcpServers": {}})
        self._lean_json({"skills": []})  # key dropped on a respawn: the stale server list goes, the file holds none
        self.assertEqual(self._real_spawn(name="dev-1").returncode, 0)
        self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"mcpServers": {}})

    # --- lean.json "manager" block and claude.ai connectors (ADR 0054)
    M365 = "https://microsoft365.mcp.claude.com/mcp"
    LISTED = ("Checking MCP server health…\n\n"
              f"claude.ai Microsoft 365: {M365} - ✔ Connected\n"
              "claude.ai Gmail: https://gmailmcp.example/mcp - ✔ Connected\n"
              "atlassian: https://a (HTTP) - ✔ Connected\n")

    def _fake_claude(self, listing):
        """A `claude` on PATH whose `mcp list` prints `listing`; the lookup cache stays in the temp folder."""
        bin_dir = Path(self.tmp.name) / "claude-bin"
        bin_dir.mkdir(exist_ok=True)
        (bin_dir / "list.txt").write_text(listing, encoding="utf-8")
        (bin_dir / "claude.py").write_text(
            "import sys, pathlib\nsys.stdout.buffer.write(pathlib.Path(__file__).with_name('list.txt').read_bytes())\n", encoding="utf-8")
        if os.name == "nt":
            (bin_dir / "claude.cmd").write_text(f'@"{sys.executable}" "%~dp0claude.py" %*\r\n', encoding="utf-8", newline="")
        else:
            (bin_dir / "claude").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{bin_dir}/claude.py" "$@"\n', encoding="utf-8")
            (bin_dir / "claude").chmod(0o755)
        self.env.update(XDG_CACHE_HOME=str(Path(self.tmp.name) / "cache"))
        self.claude_bin = bin_dir

    def _spawn_role(self, role, name):
        self._fake_herdr(live="")
        if hasattr(self, "claude_bin"):
            self.env["PATH"] = f"{self.claude_bin}{os.pathsep}{self.env['PATH']}"
        self.log.unlink(missing_ok=True)
        r = winlaunch.run_script(SCRIPT, [role, name, "--scope", "s", "--prompt", "go"], env=self.env,
                                 text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def _role_file(self, name):
        return json.loads((self.squad / "roles" / name).read_text(encoding="utf-8"))

    def test_the_manager_block_replaces_only_its_keys_and_each_group_gets_its_own_set(self):
        self._user_skills("one", "two")
        cfg = Path(self.env["CLAUDE_CONFIG_DIR"])
        (cfg / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
        (cfg / "settings.json").write_text(json.dumps({"enabledPlugins": {"p1@m": True, "p2@m": True}}), encoding="utf-8")
        (cfg / ".claude.json").write_text(json.dumps({"mcpServers": {"a": {"command": "a"}, "b": {"command": "b"}}}), encoding="utf-8")
        self._lean_json({"skills": ["one"], "plugins": ["p1"], "mcp": ["a"],
                         "manager": {"skills": ["two"], "plugins": ["p2"], "claude_md": False}})  # mcp is inherited
        self._spawn_role("dev", "dev-1")
        self._spawn_role("manager", "boss")
        lean = self.squad / "roles" / "_lean"
        for group, name, skill, plugin, md in (("others", "dev-1", "one", "p1@m", True), ("manager", "boss", "two", "p2@m", False)):
            with self.subTest(group=group):
                self.assertEqual([p.name for p in (lean / group / ".claude" / "skills").iterdir()], [skill])
                self.assertEqual((lean / group / "CLAUDE.md").exists(), md)
                self.assertEqual(list(self._role_file(f"{name}.lean-settings.json")["enabledPlugins"]), [plugin])
                self.assertEqual(list(json.loads((lean / f"{group}.mcp.json").read_text(encoding="utf-8"))["mcpServers"]), ["a"])

    def test_a_listed_connector_is_the_only_one_allowed_and_only_for_its_role(self):
        self._cfg(**{".claude.json": {"mcpServers": {"atlassian": {"type": "http", "url": "https://a"}, "local": {"command": "srv", "args": ["-x"]}}},
                     "settings.json": {"allowedMcpServers": [{"serverUrl": "https://gmailmcp.example/mcp"}]}})
        self._fake_claude(self.LISTED)
        self._lean_json({"mcp": ["atlassian", "local"], "manager": {"connectors": ["Microsoft 365"]}})
        self._spawn_role("manager", "boss")
        self.assertNotIn("--strict-mcp-config", self._start_line())
        self.assertIn(f"--settings {self.squad / 'roles' / 'boss.lean-settings.json'}", self._start_line())
        self.assertEqual(self._role_file("boss.lean-settings.json")["allowedMcpServers"],
                         [{"serverUrl": self.M365}, {"serverUrl": "https://a"}, {"serverCommand": ["srv", "-x"]}])
        self._spawn_role("dev", "dev-1")
        self.assertIn("--strict-mcp-config", self._start_line())
        self.assertNotIn(self.M365, (self.squad / "roles" / "dev-1.lean-settings.json").read_text(encoding="utf-8"))

    def test_a_missing_connector_warns_and_is_skipped_and_one_seen_before_stays_allowed(self):
        self._cfg()
        self._lean_json({"manager": {"connectors": ["Microsoft 365"]}})
        self._fake_claude("claude.ai Claude Docs: https://docs.example/mcp - ✔ Connected\n")  # another account
        r = self._spawn_role("manager", "boss")
        self.assertEqual(r.stderr.count("connector 'Microsoft 365' is not a connector of the account in use; skipped"), 1, r.stderr)
        self.assertIn("--strict-mcp-config", self._start_line())  # nothing to keep: today's start
        self._fake_claude(self.LISTED)
        self._spawn_role("manager", "boss")
        self._fake_claude(f"claude.ai Microsoft 365: {self.M365} - ! Needs authentication\n")  # account switch
        r = self._spawn_role("manager", "boss")
        self.assertIn("needs sign-in on the account in use", r.stderr)
        self.assertEqual(self._role_file("boss.lean-settings.json")["allowedMcpServers"], [{"serverUrl": self.M365}])
        self.assertEqual(self._guard("boss", "mcp__claude_ai_Microsoft_365__outlook_send_mail"), 2)  # address from the cache

    def _guard(self, name, tool):
        """Run the PreToolUse command of `name`'s settings file on one tool call; its exit code."""
        hook = self._role_file(f"{name}.lean-settings.json")["hooks"]["PreToolUse"][-1]
        self.assertEqual(hook["matcher"], "mcp__claude_ai_.*")
        script = Path(self.tmp.name) / "guard.sh"
        script.write_text("#!/usr/bin/env bash\n" + hook["hooks"][0]["command"] + "\n", encoding="utf-8", newline="\n")
        script.chmod(0o755)
        return winlaunch.run_script(script, [], env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30,
                                    input=json.dumps({"tool_name": tool}) if tool else "not json").returncode

    def test_a_listed_connector_is_read_only_except_the_opened_tools(self):
        self._cfg(**{"settings.json": {"disableAllHooks": True, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}})
        self._fake_claude(self.LISTED)
        self._lean_json({"open_tools": {"Microsoft 365": ["outlook_send_mail"]},
                         "manager": {"connectors": ["Microsoft 365", "Gmail"],
                                     "open_tools": {"Microsoft 365": ["outlook_create_draft"]}}})  # replaces the top-level one
        self._spawn_role("manager", "boss")
        m365 = "mcp__claude_ai_Microsoft_365__"
        for tool, code in ((m365 + "outlook_email_search", 0), (m365 + "outlook_create_draft", 0), (m365 + "outlook_send_mail", 2),
                           (m365 + "a_tool_added_later", 2), ("mcp__claude_ai_Gmail__search", 2), (None, 2)):
            with self.subTest(tool=tool):
                self.assertEqual(self._guard("boss", tool), code)
        merged = self._role_file("boss.lean-settings.json")
        self.assertIs(merged["disableAllHooks"], False)
        self.assertNotIn("Stop", merged["hooks"])  # the hooks the user had switched off stay off

    def test_the_guard_fails_closed(self):
        self._cfg()
        self._fake_claude(self.LISTED)
        self._lean_json({"manager": {"connectors": ["Microsoft 365"]}})
        self._spawn_role("manager", "boss")
        path = self.squad / "roles" / "boss.lean-settings.json"
        broken = self._role_file("boss.lean-settings.json")
        command = broken["hooks"]["PreToolUse"][-1]["hooks"][0]
        command["command"] = command["command"].replace("squadlean.py", "gone.py")  # a pruned plugin folder
        path.write_text(json.dumps(broken), encoding="utf-8")
        self.assertEqual(self._guard("boss", "mcp__claude_ai_Microsoft_365__get_me"), 2)
        (self.squad / "roles" / "boss2.lean-settings.json.tmp").mkdir()  # the settings file cannot be written
        r = self._spawn_role("manager", "boss2")
        self.assertIn("starts without connectors", r.stderr)
        self.assertIn("--strict-mcp-config", self._start_line())

    def test_a_later_spawn_rewrites_only_what_changed_in_the_shared_group_folder(self):
        self._user_skills("playwright-cli", "claude-accounts")
        self._spawn_role("dev", "dev-1")
        skills = self.squad / "roles" / "_lean" / "others" / ".claude" / "skills"
        same = (skills / "claude-accounts" / "SKILL.md").stat().st_ino
        (Path(self.env["CLAUDE_CONFIG_DIR"]) / "skills" / "playwright-cli" / "SKILL.md").write_text("new", encoding="utf-8")
        self._spawn_role("dev", "dev-2")
        self.assertEqual((skills / "claude-accounts" / "SKILL.md").stat().st_ino, same)  # a live agent's file is not touched
        self.assertEqual((skills / "playwright-cli" / "SKILL.md").read_text(encoding="utf-8"), "new")
        self.assertEqual([p.name for p in (self.squad / "roles" / "_lean").iterdir() if p.name.startswith(".")], [])

    def test_a_squad_folder_with_neither_file_still_exits_1(self):
        (self.squad / "process.md").unlink()
        r = self._spawn_any("--scope", "s")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no squad folder", r.stderr)

    def test_legacy_compose_failure_exits_2_and_leaves_nothing_behind(self):
        plugin = Path(self.tmp.name) / "plugin"
        root = SCRIPT.parent.parent
        for d in ("bin", "templates", ".claude-plugin"):
            shutil.copytree(root / d, plugin / d, ignore=shutil.ignore_patterns("__pycache__"))
        broken = sorted((plugin / "templates" / "squad" / "process").glob("[a-z]*.md"))[0]
        broken.write_text("not a rule file\n\n## no id\n", encoding="utf-8")
        self._fake_herdr(live="")
        r = winlaunch.run_script(plugin / "bin" / "squad-spawn", ["dev", "dev-1", "--scope", "s"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertFalse((self.squad / "roles" / "dev-1.rules.md").exists())
        self.assertFalse(self.log.exists() and "agent start" in self.log.read_text(encoding="utf-8"))
        self.assertNotIn("tab create", self.log.read_text(encoding="utf-8") if self.log.exists() else "")

    def test_an_effort_override_is_recorded_and_replayed_by_respawn(self):
        self.assertEqual(self._real_spawn("--effort", "low").returncode, 0)
        self.assertEqual((self.squad / "roles" / "dev-1.overrides").read_text(encoding="utf-8"), "effort=low\n")
        r = self._respawn_dry()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"squad-spawn dev dev-1 .*--effort low ")
        self.assertNotIn("--model", r.stdout)  # the role's default model is left to squad-spawn

    def test_no_override_writes_no_file_and_respawn_passes_none(self):
        self.assertEqual(self._real_spawn().returncode, 0)
        self.assertFalse((self.squad / "roles" / "dev-1.overrides").exists())
        out = self._respawn_dry().stdout
        self.assertNotIn("--model", out)
        self.assertNotIn("--effort", out)

    def test_a_spawn_without_overrides_removes_a_stale_file(self):
        self.assertEqual(self._real_spawn("--effort", "low").returncode, 0)
        self.assertTrue((self.squad / "roles" / "dev-1.overrides").exists())
        Path(self.tmp.name, "herdr.log").unlink()
        self.assertEqual(self._real_spawn().returncode, 0)
        self.assertFalse((self.squad / "roles" / "dev-1.overrides").exists())

    def test_a_bad_override_value_is_refused_by_spawn_and_by_respawn(self):
        r = self._real_spawn("--model", "x; touch pwned")
        self.assertEqual(r.returncode, 2)
        self.assertIn("bad --model/--effort value", r.stderr)
        self.assertFalse((self.squad / "roles").exists())
        self.assertEqual(self._real_spawn().returncode, 0)
        (self.squad / "roles").mkdir(exist_ok=True)
        (self.squad / "roles" / "dev-1.overrides").write_text("effort=low\nfuture=ignored $(x)\nmodel=a b\n", encoding="utf-8")
        r = self._respawn_dry()
        self.assertEqual(r.returncode, 1)
        self.assertIn("bad model value", r.stderr)
        (self.squad / "roles" / "dev-1.overrides").write_text("future=ignored $(x)\neffort=low\n", encoding="utf-8")
        self.assertRegex(self._respawn_dry().stdout, r"--effort low ")

    def test_a_value_starting_with_a_dash_is_refused_everywhere(self):
        for bad in ("--dangerously-skip-permissions", "-x"):
            for flag in ("--model", "--effort"):
                with self.subTest(bad=bad, flag=flag):
                    r = self._real_spawn(flag, bad)
                    self.assertEqual(r.returncode, 2)
                    self.assertIn("bad --model/--effort value", r.stderr)
        self.assertEqual(self._real_spawn().returncode, 0)
        roles = self.squad / "roles"
        roles.mkdir(exist_ok=True)
        for line in ("model=--dangerously-skip-permissions", "effort=-x"):
            with self.subTest(line=line):
                (roles / "dev-1.overrides").write_text(line + "\n", encoding="utf-8")
                self.env["LIVE"] = "dev-1"
                self.log.write_text("", encoding="utf-8")
                r = self._respawn_dry()
                self.assertEqual(r.returncode, 1)
                self.assertIn("refusing", r.stderr)
                r = winlaunch.run_script(SCRIPT.parent / "squad-respawn", ["dev-1"], env=self.env,
                                   text=True, encoding="utf-8", capture_output=True, timeout=10)
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("agent rename", self.log.read_text(encoding="utf-8"))
                self.assertNotIn("pane close", self.log.read_text(encoding="utf-8"))

    def test_a_failed_agent_start_leaves_the_old_overrides_file(self):
        self.assertEqual(self._real_spawn("--effort", "low").returncode, 0)
        herdr = Path(self.tmp.name) / "bin" / "herdr"
        head, tail = herdr.read_text(encoding="utf-8").rsplit("exit 0\n", 1)  # the script's final line
        herdr.write_text(head + '[[ "$1 $2" == "agent start" ]] && exit 1\nexit 0\n' + tail, encoding="utf-8", newline="\n")
        r = winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", "--effort", "high"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((self.squad / "roles" / "dev-1.overrides").read_text(encoding="utf-8"), "effort=low\n")

    def test_a_flat_squad_manager_keeps_its_model_across_a_respawn(self):
        self._fake_herdr(live="")
        r = winlaunch.run_script(SCRIPT, ["manager", "m-1", "--model", "sonnet"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.squad / "roles" / "m-1.overrides").read_text(encoding="utf-8"), "model=sonnet\n")
        r = self._respawn_dry("m-1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"squad-spawn manager m-1 .*--model sonnet ")

    # --- an agent on an account the PO asked for (ADR 0055)
    def _account(self, text="c2 ok: 5h 0%, week 35%", rc=0, runs_on=None):
        """A stub caccount that logs its calls; `runs_on`: the account whose sessions/ lists the started session."""
        self._fake_herdr(live="")
        home, bin_dir = Path(self.tmp.name) / "h", Path(self.tmp.name) / "bin"
        home.mkdir(exist_ok=True)
        self.checks = Path(self.tmp.name) / "checks"
        (bin_dir / "caccount").write_text(
            f"import sys\nopen({str(self.checks)!r}, 'a').write(sys.argv[1])\nprint({text!r})\nsys.exit({rc})\n", encoding="utf-8")
        (bin_dir / "caccount").chmod(0o755)
        self.env.update(HOME=str(home), SQUAD_SPAWN_ACCOUNT_WAIT="0")
        if runs_on:
            sessions = home / (".claude" if runs_on == "1" else f".claude-{runs_on}") / "sessions"
            herdr = bin_dir / "herdr"
            head, tail = herdr.read_text(encoding="utf-8").rsplit("exit 0\n", 1)
            herdr.write_text(head + f"""if [[ "$1 $2" == "agent start" ]]; then mkdir -p {sessions}
  sid=$(sed -n 's/.*--session-id \\([^ ]*\\).*/\\1/p' <<<"$*"); echo "{{\\"sessionId\\":\\"$sid\\"}}" > {sessions}/1.json; fi
exit 0
""" + tail, encoding="utf-8", newline="\n")

    def _dev(self, *args):
        return winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "s", *args], env=self.env, text=True, encoding="utf-8",
                                    capture_output=True, timeout=20)

    def test_an_asked_account_reaches_the_pane_and_stays_across_a_respawn_and_no_request_changes_nothing(self):
        self._account(runs_on="2")
        r = self._dev("--account", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--env SQUAD_ACCOUNT=2", self.log.read_text(encoding="utf-8"))
        self.assertIn("Dev c2", self.log.read_text(encoding="utf-8"))  # the tab label
        self.assertEqual((self.squad / "roles" / "dev-1.overrides").read_text(encoding="utf-8"), "account=2\n")
        self.assertIn("--account 2", self._respawn_dry().stdout)
        r = winlaunch.run_script(SCRIPT.parent / "squad-respawn", ["dev-1", "--dry-run", "--account", "default"], env=self.env, text=True,
                                 encoding="utf-8", capture_output=True, timeout=10)
        self.assertIn("--account default", r.stdout)
        self.assertNotIn("--account 2", r.stdout)
        self.log.unlink()
        self.checks.unlink()
        self.assertEqual(self._dev().returncode, 0)
        self.assertNotIn("SQUAD_ACCOUNT", self.log.read_text(encoding="utf-8"))
        self.assertFalse(self.checks.exists())
        self.assertFalse((self.squad / "roles" / "dev-1.overrides").exists())

    def test_an_account_that_cannot_work_refuses_before_anything_is_made(self):
        self._account("c2 cannot work: 5h 100% (resets 15:10), week 35%", rc=1)
        r = self._dev("--account", "2")
        self.assertEqual(r.returncode, 3)
        self.assertIn("account refused: c2 cannot work: 5h 100% (resets 15:10)", r.stderr)
        self.assertNotIn("tab create", self.log.read_text(encoding="utf-8") if self.log.exists() else "")
        self.assertNotIn("dev-1", (self.squad / "roster.md").read_text(encoding="utf-8"))

    def test_a_session_that_comes_up_on_another_account_is_closed(self):
        self._account(runs_on="1")
        r = self._dev("--account", "2", "--prompt", "Task 1.")
        self.assertEqual(r.returncode, 3)
        self.assertIn("came up on account 1, not 2", r.stderr)
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("tab close t-new", log)
        self.assertNotIn("agent prompt", log)
        self.assertNotIn("dev-1", (self.squad / "roster.md").read_text(encoding="utf-8"))

    def test_the_account_line_of_a_ticket(self):
        sys.path.insert(0, str(BIN))
        import squadaccount
        scope = self.squad / "scopes" / "s"
        (scope / "tasks").mkdir(parents=True)
        for line, want in (("Aim: x", ""), ("Account: 2", "2"), ("Owner: a \u00b7 Account: c3 \u00b7 Size: S", "3"), ("Account: default", "")):
            (scope / "tasks" / "03-x.md").write_text(f"# 03\n\n{line}\n", encoding="utf-8")
            self.assertEqual(squadaccount.of_ticket("03", str(scope), self.tmp.name), want, line)
        (scope / "tasks" / "03-x.md").write_text("# 03\n\nAccount: work\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            squadaccount.of_ticket("03", str(scope), self.tmp.name)

    def test_dry_run_records_nothing(self):
        self.spawn("dev", "--effort", "low")
        self.assertFalse((self.squad / "roles").exists())


ALL_ROLES_TEAM = "ba, team-lead, tech-lead, qa-white, qa-black, designer, architect"


def scoped_squad(root, goal_of_sc2="g1", team=ALL_ROLES_TEAM):
    """A squad in the per-scope layout: scopes/sc1 (lone), scopes/sc2 (in goal g1), goals/g1. Both scopes have
    `team:` (every role on it unless `team` says otherwise)."""
    squad = Path(root) / ".claude" / "squads" / "t"
    header = "| Agent | Role | Scope | Owns | Status | Session |\n|---|---|---|---|---|---|\n"
    for d, goal in (("scopes/sc1", ""), ("scopes/sc2", goal_of_sc2), ("goals/g1", None)):
        (squad / d).mkdir(parents=True)
        (squad / d / "roster.md").write_text(header, encoding="utf-8")
        if goal is not None:
            (squad / d / "scope.md").write_text(f"# Scope\n\ngoal: {goal}\ntouches:\nteam: {team}\n", encoding="utf-8")
    (squad / "process.md").write_text("x", encoding="utf-8")
    return squad


def add_task_fixtures(scope, nns, duties="design-notes=dev, tech-ac=qa-white", files="`bin/squad-spawn`"):
    """Tickets `tasks/NN-t.md` with the Duties:/Files: lines, and the manager and both QA rows `--task` needs."""
    (scope / "tasks").mkdir(exist_ok=True)
    for nn in nns:
        (scope / "tasks" / f"{nn}-t.md").write_text(f"# {nn}: t\nStatus: ready-for-agent\nDuties: {duties}\nFiles: {files}\n", encoding="utf-8")
    with (scope / "roster.md").open("a", encoding="utf-8") as fh:
        fh.write("| t-mgr | manager | sc1 |  | live | s1 |\n| t-qaw | qa-whitebox | sc1 |  | live | s2 |\n"
                 "| t-qab | qa-blackbox | sc1 |  | live | s3 |\n")


class SpawnScopedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad))

    def tearDown(self):
        self.tmp.cleanup()

    def run_spawn(self, role, name, *args):
        return winlaunch.run_script(SCRIPT, [role, name, "--dry-run", *args], env=self.env,
                              text=True, encoding="utf-8", capture_output=True, timeout=10)

    def test_lone_scope_agent_gets_scope_dir_and_no_goal_dir(self):
        r = self.run_spawn("tech-lead", "t-tech-sc1", "--scope", "sc1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--env SCOPE_DIR={self.squad}/scopes/sc1", r.stdout)
        self.assertIn("--env SQUAD_SCOPE=sc1", r.stdout)
        self.assertNotIn("GOAL_DIR", r.stdout)
        self.assertIn(f"--squad-dir {self.squad}/scopes/sc1 --set-session t-tech-sc1", r.stdout)

    def test_scope_in_a_goal_also_gets_goal_dir(self):
        r = self.run_spawn("tech-lead", "t-tech-sc2", "--scope", "sc2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--env SCOPE_DIR={self.squad}/scopes/sc2", r.stdout)
        self.assertIn(f"--env GOAL_DIR={self.squad}/goals/g1", r.stdout)

    def test_goal_manager_gets_goal_dir_and_no_scope_dir(self):
        r = self.run_spawn("manager", "t-mgr-g1", "--goal", "g1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--env GOAL_DIR={self.squad}/goals/g1", r.stdout)
        self.assertNotIn("SCOPE_DIR", r.stdout)
        self.assertIn(f"--squad-dir {self.squad}/goals/g1 --set-session t-mgr-g1", r.stdout)

    def test_developer_worktree_and_branch_are_grouped_by_scope(self):
        repo = self.root / "code"
        repo.mkdir()
        r = self.run_spawn("dev", "t-dev-sc1-1", "--scope", "sc1", "--repo", str(repo))
        self.assertEqual(r.returncode, 0, r.stderr)
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-1"
        self.assertIn(f"worktree add {wt} -b squad/t/sc1/t-dev-sc1-1", r.stdout)
        self.assertIn(f"--cwd {wt}", r.stdout)

    def test_base_makes_the_new_branch_start_from_a_passed_branch_or_commit(self):
        repo = self.root / "code"
        repo.mkdir()
        r = self.run_spawn("dev", "t-dev-sc1-2", "--scope", "sc1", "--repo", str(repo), "--base", "squad/t/sc1/t-dev-sc1-1")
        self.assertEqual(r.returncode, 0, r.stderr)
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-2"
        self.assertIn(f"worktree add {wt} -b squad/t/sc1/t-dev-sc1-2 squad/t/sc1/t-dev-sc1-1", r.stdout)

    def test_real_spawn_with_base_branches_from_the_passed_commit_not_from_head(self):
        repo = self.root / "code"
        repo.mkdir()
        g = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8",
                                      env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}).stdout.strip()
        g("init", "-q", "-b", "main")
        g("commit", "-q", "--allow-empty", "-m", "init")
        g("branch", "passed")
        g("checkout", "-q", "passed")
        g("commit", "-q", "--allow-empty", "-m", "passed work")
        g("checkout", "-q", "main")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(self.root / "h.log"))
        r = winlaunch.run_script(SCRIPT, ["dev", "t-dev-sc1-2", "--scope", "sc1", "--repo", str(repo), "--base", "passed"],
                           env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-2"
        self.assertEqual(g("-C", str(wt), "rev-parse", "HEAD"), g("rev-parse", "passed"))
        self.assertNotEqual(g("rev-parse", "main"), g("rev-parse", "passed"))

    def test_base_with_an_existing_worktree_folder_is_refused(self):
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-2"
        wt.mkdir(parents=True)
        r = self.run_spawn("dev", "t-dev-sc1-2", "--scope", "sc1", "--repo", str(self.root / "not-a-git-repo"), "--base", "main")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(str(wt), r.stderr)
        self.assertIn("--base", r.stderr)
        self.assertNotIn("worktree add", r.stdout)
        self.assertNotIn("herdr", r.stdout)

    def test_base_with_worktree_flag_is_refused(self):
        old = self.root / ".worktrees" / "dev-board-1"
        old.mkdir(parents=True)
        r = self.run_spawn("dev", "t-dev-sc1-1", "--scope", "sc1", "--worktree", str(old), "--base", "main", "--repo", str(self.root))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(str(old), r.stderr)
        self.assertIn("--base", r.stderr)
        self.assertNotIn("herdr", r.stdout)

    def test_existing_worktree_folder_without_base_is_reused(self):
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-2"
        wt.mkdir(parents=True)
        r = self.run_spawn("dev", "t-dev-sc1-2", "--scope", "sc1", "--repo", str(self.root))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--cwd {wt}", r.stdout)

    def test_real_second_spawn_with_another_base_is_refused_and_keeps_the_commit(self):
        repo = self.root / "code"
        repo.mkdir()
        g = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8",
                                      env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}).stdout.strip()
        g("init", "-q", "-b", "main")
        g("commit", "-q", "--allow-empty", "-m", "init")
        g("branch", "passed")
        g("checkout", "-q", "passed")
        g("commit", "-q", "--allow-empty", "-m", "passed work")
        g("checkout", "-q", "main")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(self.root / "h.log"))
        run = lambda base: winlaunch.run_script(SCRIPT, ["dev", "t-dev-sc1-2", "--scope", "sc1", "--repo", str(repo), "--base", base],
                                          env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(run("passed").returncode, 0)
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-2"
        r = run("main")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(g("-C", str(wt), "rev-parse", "HEAD"), g("rev-parse", "passed"))

    def test_base_needs_repo(self):
        self.assertNotEqual(self.run_spawn("dev", "t-dev-sc1-2", "--scope", "sc1", "--base", "main").returncode, 0)

    def test_worktree_flag_reuses_an_existing_worktree_wherever_it_is(self):
        old = self.root / ".worktrees" / "dev-board-1"
        old.mkdir(parents=True)
        r = self.run_spawn("dev", "t-dev-sc1-1", "--scope", "sc1", "--worktree", str(old))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--cwd {old}", r.stdout)
        self.assertNotIn("worktree add", r.stdout)

    def test_worktree_flag_must_exist(self):
        r = self.run_spawn("dev", "t-dev-sc1-1", "--scope", "sc1", "--worktree", str(self.root / "nope"))
        self.assertNotEqual(r.returncode, 0)

    def test_scope_or_goal_is_required(self):
        r = self.run_spawn("dev", "t-dev-x")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--scope or --goal", r.stderr)

    def test_unknown_scope_or_goal_is_refused(self):
        self.assertNotEqual(self.run_spawn("dev", "t-dev-x", "--scope", "nope").returncode, 0)
        self.assertNotEqual(self.run_spawn("manager", "t-mgr-x", "--goal", "nope").returncode, 0)

    def test_scope_and_goal_together_are_refused(self):
        self.assertNotEqual(self.run_spawn("manager", "t-mgr-x", "--scope", "sc1", "--goal", "g1").returncode, 0)

    def test_a_goal_manager_has_no_worktree(self):
        r = self.run_spawn("manager", "t-mgr-g1", "--goal", "g1", "--repo", str(self.root))
        self.assertNotEqual(r.returncode, 0)

    def test_real_spawn_writes_the_roster_row_in_the_scope_folder(self):
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(self.root / "h.log"))
        r = winlaunch.run_script(SCRIPT, ["tech-lead", "t-tech-sc1", "--scope", "sc1"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| t-tech-sc1 | tech-lead | sc1 |", (self.squad / "scopes" / "sc1" / "roster.md").read_text(encoding="utf-8"))
        self.assertNotIn("t-tech-sc1", (self.squad / "scopes" / "sc2" / "roster.md").read_text(encoding="utf-8"))


class SpawnHoldTest(unittest.TestCase):
    """Ticket 20: an active switch or sleep hold refuses a spawn, except the respawn of a name it does not list."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad))

    def hold(self, scope, *names):
        (self.squad / "scopes" / scope / "switch.hold").write_text(
            json.dumps({"until": time.time() + 600, "names": list(names)}), encoding="utf-8")

    def spawn(self, *args):
        return winlaunch.run_script(SCRIPT, ["tech-lead", "t-tech-sc1", "--scope", "sc1", *args], env=self.env,
                                    text=True, encoding="utf-8", capture_output=True, timeout=30)

    def test_a_held_home_refuses_before_any_herdr_call_or_write(self):  # AC5
        bin_dir, calls = self.root / "bin", self.root / "h.log"
        bin_dir.mkdir()
        (bin_dir / "herdr").write_text(f'#!/usr/bin/env bash\necho "$@" >> {calls}\n', encoding="utf-8", newline="\n")
        (bin_dir / "herdr").chmod(0o755)
        self.env["PATH"] = f"{bin_dir}:{os.environ['PATH']}"
        self.hold("sc1")
        home = self.squad / "scopes" / "sc1"
        before = sorted(p.name for p in home.iterdir()), (home / "roster.md").read_text(encoding="utf-8")
        r = self.spawn()
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(f"account switch or sleep hold ({home}/switch.hold): spawn t-tech-sc1 after it ends", r.stderr)
        self.assertFalse(calls.exists())
        self.assertEqual((sorted(p.name for p in home.iterdir()), (home / "roster.md").read_text(encoding="utf-8")), before)

    def test_a_respawn_passes_unless_a_hold_lists_the_name(self):  # AC6
        self.env["SQUAD_RESPAWN"] = "1"
        self.hold("sc1", "t-dev-sc1")
        r = self.spawn("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hold("sc1", "t-tech-sc1")
        r = self.spawn("--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("account switch or sleep hold", r.stderr)

    def test_a_hold_in_the_callers_scope_refuses(self):  # AC7
        self.hold("sc2")
        self.env["SCOPE_DIR"] = str(self.squad / "scopes" / "sc2")
        r = self.spawn("--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("scopes/sc2/switch.hold", r.stderr)


class SpawnWatchdogTest(unittest.TestCase):
    """The home's watchdog starts at the first non-Manager spawn (watchdog-blocked 02). The fake herdr only logs `tab create`."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad))
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        self.hlog = self.root / "h.log"
        self.env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", HERDR_LOG=str(self.hlog))
        self.env.pop("SQUAD_WATCHDOG", None)

    def spawn_real(self, role, name, *args):
        r = winlaunch.run_script(SCRIPT, [role, name, *args], env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def tabs(self):
        log = self.hlog.read_text(encoding="utf-8") if self.hlog.exists() else ""
        return [l for l in log.splitlines() if l.startswith("tab create") and "--label watchdog" in l]

    def beat(self, home):
        (home / "watchdog.state.json").write_text(json.dumps({"beat": time.time()}), encoding="utf-8")

    def test_first_non_manager_spawn_starts_the_homes_watchdog_once_and_a_manager_none(self):  # AC2
        self.spawn_real("manager", "t-mgr-sc1", "--scope", "sc1")
        self.assertEqual(self.tabs(), [])
        r = self.spawn_real("team-lead", "t-tl-sc1", "--scope", "sc1")
        self.assertEqual(json.loads(r.stdout)["status"], "ready")  # stdout stays one JSON line
        self.assertEqual(len(self.tabs()), 1)
        self.assertIn(f"--cwd {self.squad}/scopes/sc1 ", self.tabs()[0])
        self.beat(self.squad / "scopes" / "sc1")
        self.spawn_real("tech-lead", "t-tech-sc1", "--scope", "sc1")
        self.assertEqual(len(self.tabs()), 1)

    def test_a_scope_in_a_goal_also_starts_the_goals_watchdog(self):  # AC3
        self.spawn_real("team-lead", "t-tl-sc2", "--scope", "sc2")
        cwds = sorted(t.split("--cwd ")[1].split(" ")[0] for t in self.tabs())
        self.assertEqual(cwds, [f"{self.squad}/goals/g1", f"{self.squad}/scopes/sc2"])

    def test_a_failing_watchdog_start_warns_and_never_fails_the_spawn(self):  # AC6
        fail = self.root / "bin" / "python3"
        fail.write_text('#!/usr/bin/env bash\n[[ " $* " == *squad-watchdog* ]] && { echo boom >&2; exit 1; }\n'
                        f'exec {sys.executable} "$@"\n', encoding="utf-8", newline="\n")
        fail.chmod(0o755)
        r = self.spawn_real("team-lead", "t-tl-sc1", "--scope", "sc1")
        self.assertIn("could not start the watchdog", r.stderr)
        self.assertEqual(json.loads(r.stdout)["name"], "t-tl-sc1")


class SpawnTaskPromptTest(unittest.TestCase):
    """`--task NN` builds the first prompt (ticket 06): HANDIN target by team, refusals before any side effect."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        fake_herdr(self.bin)
        self.log = self.root / "h.log"

    def scope(self, team, ticket_lines="Duties: tech-ac=qa-white\nFiles: `bin/x`\n", rows=""):
        shutil.rmtree(self.root / ".claude", ignore_errors=True)
        squad = scoped_squad(self.root, team=team)
        self.squad = squad
        sc = squad / "scopes" / "sc1"
        add_task_fixtures(sc, ())
        (sc / "tasks").mkdir(exist_ok=True)
        (sc / "tasks" / "07-t.md").write_text(f"# 07: t\nStatus: ready-for-agent\n{ticket_lines}", encoding="utf-8")
        with (sc / "roster.md").open("a", encoding="utf-8") as fh:
            fh.write(rows)
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(squad), HERDR_LOG=str(self.log), PATH=f"{self.bin}:{os.environ['PATH']}")
        return sc

    def spawn(self, *args, role="dev", dry=True):
        return winlaunch.run_script(SCRIPT, [role, "t-dev-sc1-1", "--scope", "sc1", *args, *(["--dry-run"] if dry else [])],
                                    env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30)

    def prompt_of(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        (line,) = [l for l in r.stdout.splitlines() if l.startswith("would run: herdr agent prompt")]
        return line

    def test_a_qa_team_hands_in_to_both_qas(self):  # AC1, AC2
        self.scope("qa-white, qa-black")
        p = self.prompt_of(self.spawn("--task", "07", "--prompt", "EXTRA"))
        self.assertIn("HANDIN to t-qaw and t-qab", p)
        self.assertIn("Ticket 07 of scope sc1", p)
        self.assertTrue(p.endswith(" EXTRA"), p)  # --prompt text comes after the built part

    def test_a_no_qa_team_hands_in_to_the_team_lead_and_a_roster_without_one_is_refused(self):  # AC2
        self.scope("team-lead", rows="| t-tl | team-lead | sc1 |  | live | s4 |\n")
        self.assertIn("HANDIN to t-tl.", self.prompt_of(self.spawn("--task", "07", "--prompt", "x")))
        self.scope("none")
        r = self.spawn("--task", "07", "--prompt", "x")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("roster.md has no team-lead row", r.stderr)

    def refused(self, *args, msg):
        r = self.spawn(*args, dry=False)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(msg, r.stderr)
        self.assertFalse(self.log.exists() and self.log.read_text(encoding="utf-8").strip(), "herdr was called")
        self.assertFalse((self.root / ".worktrees").exists())

    def test_a_ticket_with_a_missing_field_or_roster_row_stops_the_spawn(self):  # AC3, T1
        self.scope("qa-white, qa-black", ticket_lines="Files: x\n")
        self.refused("--task", "07", msg="no Duties: line")
        self.scope("qa-white, qa-black", ticket_lines="Duties: a=b\n")
        self.refused("--task", "07", msg="no Files: line")
        self.refused("--task", "99", msg="no ticket file for task 99")
        self.refused("--task", "../x", msg="bad --task value")
        self.scope("team-lead")  # a Team Lead on the team but no roster row
        self.refused("--task", "07", msg="no team-lead row")
        self.assertEqual(self.spawn("--task", "07", "--dry-run", dry=False).returncode, 2)

    def test_integration_and_inline_files_and_aim_build_the_prompt(self):  # ticket 12 AC4, AC5
        sc = self.scope("qa-white, qa-black")
        (sc / "tasks" / "integration.md").write_text(
            "# Task integration\n\nDepends on: none \u00b7 Files: `bin/squadtask.py`\nDuties: merge the siblings\n", encoding="utf-8")
        p = self.prompt_of(self.spawn("--task", "integration"))
        self.assertIn("Ticket integration of scope sc1", p)
        self.assertIn('"`bin/squadtask.py`"', p)
        r = self.spawn("--task", "integration", "--repo", str(self.root))
        self.assertIn("squad-task claim integration", r.stdout)
        # Duties inline after ` \u00b7 ` and from the draft when the ticket has none; the Aim line when nothing has
        (sc / "tasks" / "08-t.md").write_text("# 08\nStatus: ready-for-agent\nAim: Short aim\nFiles: `bin/x`\n", encoding="utf-8")
        self.assertIn('"Short aim"', self.prompt_of(self.spawn("--task", "08")))
        (sc / "tasks" / "09-t.md").write_text("# 09\nStatus: ready-for-agent\nFiles: `bin/x`\n", encoding="utf-8")
        self.log.unlink(missing_ok=True)  # the dry runs above listed agents
        self.refused("--task", "09", msg="no Duties: line")
        self.refused("--task", "SQ-10", msg="bad --task value")

    def test_ticket_lines_are_quoted_data_and_nothing_runs(self):  # T4
        evil = "`a` \"q\" $(touch pwned) ; touch pwned2 \\n"
        self.scope("qa-white, qa-black", ticket_lines=f"Duties: x\nFiles: {evil}\n")
        p = self.prompt_of(self.spawn("--task", "07"))
        self.assertIn(json.dumps(evil.strip()), p)
        self.assertFalse(list(self.root.rglob("pwned*")))

    def test_a_checker_gets_a_prompt_and_claims_nothing(self):  # T6
        self.scope("qa-white, qa-black")
        r = self.spawn("--task", "07", role="qa-whitebox")
        p = self.prompt_of(r)
        self.assertIn("the Developer who owns the ticket", p)
        self.assertNotIn("warning", r.stderr.replace("legacy squad", ""))
        self.assertNotIn("squad-task claim", r.stdout)
        self.scope("qa-white, qa-black", rows="| t-dev-z | dev | sc1 | ticket 07 | live | s9 |\n")
        self.assertIn("when t-dev-z sends HANDIN", self.prompt_of(self.spawn("--task", "07", role="qa-blackbox")))


class SpawnTaskClaimTest(unittest.TestCase):
    """`--task NN` (dev only): a claim event once the pane is up (design 5.2). Warns, never fails the spawn."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        self.repo = self.root / "code"
        self.repo.mkdir()
        self.git = lambda *a: subprocess.run(
            ["git", *a], cwd=self.repo, check=True, capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                 "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}).stdout.strip()
        self.git("init", "-q", "-b", "main")
        self.git("commit", "-q", "--allow-empty", "-m", "init")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        add_task_fixtures(self.squad / "scopes" / "sc1", ("03", "04"))  # --task now builds a prompt: it needs a ticket and roster
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad), HERDR_LOG=str(self.root / "h.log"),
                        PATH=f"{bin_dir}:{os.environ['PATH']}")

    def spawn(self, *args, role="dev", name="t-dev-sc1-1", env=None):
        return winlaunch.run_script(SCRIPT, [role, name, "--scope", "sc1", *args], env=env or self.env, text=True,
                                    encoding="utf-8", capture_output=True, timeout=30)

    def events(self):
        return [json.loads(l) for f in (self.squad / "task-events").glob("*.jsonl")
                for l in f.read_text(encoding="utf-8").splitlines()]

    def test_task_claims_the_ticket_for_the_agent_and_its_branch(self):  # AC2, T7
        r = self.spawn("--repo", str(self.repo), "--task", "03")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "ready")  # stdout stays the one JSON line
        (ev,) = self.events()
        self.assertEqual((ev["ev"], ev["task"], ev["by"], ev["branch"]), ("claim", "03", "t-dev-sc1-1", "squad/t/sc1/t-dev-sc1-1"))

    def test_the_task_id_table_agrees_across_python_jq_and_bash(self):  # ticket 12 AC6
        sys.path.insert(0, str(BIN))
        import squadtask
        table = {"12": True, "007": True, "integration": True, "promotion": True, "12x": False, "SQ-10": False,
                 "Integration": False, "integration2": False, "": False}
        for tid, valid in table.items():
            self.assertEqual(squadtask.is_task_id(tid), valid, tid)
            if tid:  # bash: squad-spawn refuses a bad --task value before any other check
                r = self.spawn("--task", tid, "--dry-run")
                self.assertEqual("bad --task value" in r.stderr, not valid, (tid, r.stderr))
            msg = "HANDIN %s: branch b, commit abc1234" % tid
            hook_env = {k: v for k, v in os.environ.items() if not k.startswith(("SQUAD_", "SCOPE_DIR", "GOAL_DIR"))}
            squad = self.root / "logsquad"
            (squad / "iterations").mkdir(parents=True, exist_ok=True)
            hook_env.update(SQUAD_NAME="t-dev", SQUAD_DIR=str(squad))
            winlaunch.run_script(BIN / "squad-log-message", input=json.dumps({
                "hook_event_name": "PostToolUse", "tool_name": "SendMessage", "tool_input": {"to": "m", "message": msg},
                "tool_response": {"success": True, "msg_id": "m-" + tid}}), text=True, encoding="utf-8", env=hook_env,
                capture_output=True, timeout=10)
        recs = [json.loads(l) for l in (self.root / "logsquad" / "messages.jsonl").read_text(encoding="utf-8").splitlines()]
        for rec in recs:
            tid = rec["msg_id"][2:]
            if tid not in ("SQ-10", ""):  # a first-token rule id is still logged as history (jq only)
                self.assertEqual(rec["task"] == tid, table[tid], tid)

    def test_claim_with_an_open_blocker_is_recorded_with_w1_and_never_refused(self):  # AC8
        drafts = self.squad / "scopes" / "sc1" / "tasks"
        drafts.mkdir(exist_ok=True)
        (drafts / "03-t.md").write_text("# 03\n\nStatus: ready-for-agent\nBlocked by: 02\nDuties: tech-ac=qa-white\nFiles: x\n", encoding="utf-8")
        r = self.spawn("--repo", str(self.repo), "--task", "03")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "ready")
        self.assertIn("W1", r.stderr)
        (ev,) = self.events()
        self.assertEqual(ev["ev"], "claim")
        self.assertTrue(ev["warn"][0].startswith("W1"), ev["warn"])

    def test_env_task_claims_too_and_a_worktree_respawn_does_not_reclaim(self):  # T7
        r = self.spawn("--repo", str(self.repo), env={**self.env, "SQUAD_SPAWN_TASK": "04"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([e["task"] for e in self.events()], ["04"])
        wt = self.root / ".worktrees" / "t" / "sc1" / "t-dev-sc1-1"
        r = self.spawn("--worktree", str(wt), "--task", "04", name="t-dev-sc1-2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.events()), 1)

    def test_dry_run_plans_the_claim_and_writes_nothing_and_a_non_dev_ignores_task(self):  # T7
        r = self.spawn("--repo", str(self.repo), "--task", "03", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"would run: squad-task claim 03 --scope-home \S+/scopes/sc1 --owner t-dev-sc1-1 --branch squad/t/sc1/t-dev-sc1-1")
        self.assertFalse((self.squad / "task-events").exists())
        r = self.spawn("--task", "03", "--dry-run", role="tech-lead", name="t-tech-sc1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--task ignored", r.stderr)
        self.assertNotIn("squad-task claim", r.stdout)

    def test_a_process_coach_spawn_prints_the_coach_rules_and_other_roles_do_not(self):  # 10 T5
        r = self.spawn("--prompt", "go", role="process-coach", name="t-coach-sc1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "ready")  # stdout stays the one JSON line
        self.assertIn("## ITER-6c", r.stderr)
        r = self.spawn("--prompt", "go", role="tech-lead", name="t-tech-sc1")
        self.assertNotIn("ITER-6c", r.stderr + r.stdout)

    def test_a_bad_task_value_is_refused_and_a_claim_failure_never_fails_the_spawn(self):  # T1
        self.assertEqual(self.spawn("--task", "x3", "--dry-run").returncode, 2)
        shutil.copytree(BIN, self.root / "p" / "bin", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "templates", self.root / "p" / "templates")
        broken = self.root / "p" / "bin" / "squad-task"
        broken.write_text("#!/usr/bin/env bash\nexit 9\n", encoding="utf-8")
        script = self.root / "p" / "bin" / "squad-spawn"
        r = winlaunch.run_script(script, ["dev", "t-dev-sc1-1", "--scope", "sc1", "--repo", str(self.repo), "--task", "03", "--prompt", "go"],
                                 env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)


class SpawnLabelTest(unittest.TestCase):
    """The tab label is "<emoji> <Role>[ n][ · title]"; the address name stays as it is."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake_herdr(bin_dir)
        self.log = self.root / "herdr.log"
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad), HERDR_LOG=str(self.log),
                        PATH=f"{bin_dir}:{os.environ['PATH']}")

    def tearDown(self):
        self.tmp.cleanup()

    def spawn(self, role, name, *args, scope="sc1"):
        where = ("--goal", scope) if role == "manager" and scope.startswith("g") else ("--scope", scope)
        r = winlaunch.run_script(SCRIPT, [role, name, *where, *args], env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def calls(self, prefix):
        return [l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith(prefix)]

    def test_title_goes_after_the_role_and_the_env_keeps_the_address_name(self):
        self.spawn("tech-lead", "t-tech-sc1", "--title", "plan")
        (create,) = self.calls("tab create")
        self.assertIn("--label 🤖 Tech Lead · plan --no-focus", create)
        self.assertIn("--env SQUAD_NAME=t-tech-sc1", create)
        self.assertNotIn("t-tech-sc1 ·", create)

    def test_refused_spawn_of_a_live_name_keeps_its_stored_label(self):
        self.spawn("tech-lead", "t-tech-sc1", "--title", "plan")
        store = self.squad / "scopes" / "sc1" / "labels" / "t-tech-sc1.json"
        before = store.read_text(encoding="utf-8")
        self.env["LIVE"] = "t-tech-sc1"
        calls = self.log.read_text(encoding="utf-8")
        for extra in (["--title", "OTHER"], []):
            r = winlaunch.run_script(SCRIPT, ["tech-lead", "t-tech-sc1", "--scope", "sc1", *extra],
                               env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=20)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("already live", r.stderr)
            self.assertEqual(store.read_text(encoding="utf-8"), before)
        self.assertEqual(self.calls("tab rename"), [])
        self.assertNotIn("tab create", self.log.read_text(encoding="utf-8")[len(calls):])

    def test_no_title_means_no_separator_and_a_manager_has_the_crab(self):
        self.spawn("manager", "t-mgr-sc1")
        self.assertIn("--label 🦀 Manager --no-focus", self.calls("tab create")[0])
        self.assertNotIn(" · ", self.calls("tab create")[0])

    def test_a_goal_manager_stores_its_label_in_the_goal_folder(self):
        self.spawn("manager", "t-mgr-g1", scope="g1")
        self.assertTrue((self.squad / "goals" / "g1" / "labels" / "t-mgr-g1.json").is_file())

    def test_a_second_live_dev_renames_the_first_and_gets_number_two(self):
        self.spawn("dev", "t-dev-sc1-1")
        self.env["LIVE"] = "t-dev-sc1-1"
        self.env["LC_ALL"] = "C.UTF-8"  # emoji argv to `herdr tab rename` needs a UTF-8 fs encoding (always so on Windows)
        self.spawn("dev", "t-dev-sc1-2")
        self.assertIn("tab rename tab-t-dev-sc1-1 🤖 Dev 1", self.log.read_text(encoding="utf-8"))
        self.assertIn("--label 🤖 Dev 2 --no-focus", self.calls("tab create")[1])

    def test_the_label_never_holds_the_squad_or_scope_name(self):
        self.spawn("qa-whitebox", "t-qaw-sc1")
        self.assertNotIn("sc1", self.calls("tab create")[0].split("--env")[0])

    def test_a_title_with_spaces_quotes_or_a_substitution_is_data(self):
        self.spawn("ba", "t-ba-sc1", "--title", "it's $(touch pwned) `x`")
        self.assertIn("--label 🤖 BA · it's $(touch pwned) `x` --no-focus", self.calls("tab create")[0])
        self.assertFalse((self.root / "pwned").exists())

    def test_a_failing_squad_label_still_starts_the_agent_with_the_name_and_a_warning(self):
        stub = self.root / "plugin"
        shutil.copytree(BIN, stub / "bin", ignore=shutil.ignore_patterns("__pycache__"))  # copies: squad-spawn finds its plugin via the real path
        os.symlink(ROOT / "agents", stub / "agents")
        os.symlink(ROOT / "templates", stub / "templates")
        (stub / "bin" / "squad-label").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        (stub / "bin" / "squad-label").chmod(0o755)
        r = winlaunch.run_script(stub / "bin" / "squad-spawn", ["ba", "t-ba-sc1", "--scope", "sc1"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("warning", r.stderr)
        self.assertIn("--label t-ba-sc1 --no-focus", self.calls("tab create")[0])

    def test_dry_run_prints_the_label_and_writes_no_store_file(self):
        r = winlaunch.run_script(SCRIPT, ["dev", "t-dev-sc1-1", "--scope", "sc1", "--title", "x", "--dry-run"],
                           env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--label 🤖 Dev · x --no-focus", r.stdout)
        self.assertFalse((self.squad / "scopes" / "sc1" / "labels").exists())


class SpawnLegacyPromptTest(unittest.TestCase):
    """No role's first prompt carries a process-update sentence, whatever the squad's process.md says."""
    setUp, tearDown, calls = SpawnLabelTest.setUp, SpawnLabelTest.tearDown, SpawnLabelTest.calls

    def spawn(self, squad_text, role="manager", name="t-mgr-sc1", *args):
        (self.squad / "process.md").write_text(squad_text, encoding="utf-8")
        r = winlaunch.run_script(BIN / "squad-spawn", [role, name, "--scope", "sc1", *args], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r, (self.calls("agent prompt") or [""])[0]

    def attached(self, name):  # the legacy "rules are attached" sentence (ticket 24)
        return f"Your process rules are attached to this session ({self.squad}/scopes/sc1/roles/{name}.rules.md); read no other rule file. Read the data files (scope, goal, plan, tickets, base failures, changelog) your rules or task name."


class _GateBase(unittest.TestCase):
    """Per-scope squad `t`, scope sc1, a fake herdr that logs every call; `self.created()` lists what a spawn made."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        self.scope = self.squad / "scopes/sc1"
        self.scope_md = self.scope / "scope.md"
        fake = self.root / "fakebin"
        fake.mkdir()
        fake_herdr(fake)
        self.log = self.root / "herdr.log"
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad), HERDR_LOG=str(self.log),
                        PATH=f"{fake}:{os.environ['PATH']}")

    def set_scope(self, text):
        self.scope_md.write_text(text, encoding="utf-8", newline="")

    def spawn(self, role="dev", name="gate-1", *args, script=SCRIPT, env=None):
        return winlaunch.run_script(script, [role, name, "--scope", "sc1", "--prompt", "go", *args], env=env or self.env,
                              text=True, encoding="utf-8", capture_output=True, timeout=30)

    def created(self):
        """Everything a refused spawn must not leave: a herdr call, a roster row, a label, a rules file."""
        out = []
        if self.log.exists():
            out.append("herdr")
        if "gate-" in (self.scope / "roster.md").read_text(encoding="utf-8"):
            out.append("roster")
        out += [f.name for f in (self.scope / "roles").glob("*")] if (self.scope / "roles").exists() else []
        return out


class SpawnTeamGateTest(_GateBase):
    def test_a_role_not_on_the_team_exits_1_naming_the_role_and_scope_md_and_creates_nothing(self):
        self.set_scope("# Scope\n\nteam: ba, qa-white\n")
        for role in ("tech-lead", "qa-blackbox", "designer", "architect"):
            for extra in (("--dry-run",), ()):
                with self.subTest(role=role, extra=extra):
                    r = self.spawn(role, "gate-1", *extra)
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertIn(f"role {role} is not on the team in {self.scope_md}", r.stderr)
                    self.assertEqual(self.created(), [])

    def test_the_team_lead_is_always_on_the_team(self):  # task 02
        self.set_scope("# Scope\n\nteam: ba, qa-white\n")
        r = self.spawn("team-lead", "gate-1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("is not on the team", r.stderr)

    def test_qa_whitebox_is_gated_on_qa_white_and_qa_blackbox_on_qa_black(self):
        for team, role, ok in (("qa-white", "qa-whitebox", True), ("qa-black", "qa-whitebox", False),
                               ("qa-black", "qa-blackbox", True), ("qa-white", "qa-blackbox", False),
                               ("ba, tech-lead", "qa-whitebox", False)):
            with self.subTest(team=team, role=role):
                self.set_scope(f"# Scope\n\nteam: {team}\n")
                r = self.spawn(role, "gate-1", "--dry-run")
                self.assertEqual(r.returncode, 0 if ok else 1, r.stderr)

    def test_dev_process_coach_and_manager_need_no_team_entry_when_the_team_is_none(self):
        self.set_scope("# Scope\n\nteam: none\n")
        for role in ("dev", "process-coach", "manager"):
            with self.subTest(role=role):
                self.assertEqual(self.spawn(role, "gate-1", "--dry-run").returncode, 0)
        self.assertEqual(self.spawn("ba", "gate-1", "--dry-run").returncode, 1)

    def test_an_undecided_team_refuses_every_role_but_the_manager(self):
        for text in ("# Scope\n\nteam:\n", "# Scope\n\ntouches:\n"):
            for role in ("ba", "team-lead", "tech-lead", "qa-whitebox", "qa-blackbox", "dev", "process-coach", "designer", "architect"):
                with self.subTest(text=text, role=role):
                    self.set_scope(text)
                    r = self.spawn(role, "gate-1")
                    self.assertEqual(r.returncode, 1, r.stderr)
                    self.assertIn("team is undecided", r.stderr)
                    self.assertIn(str(self.scope_md), r.stderr)
                    self.assertEqual(self.created(), [])
            self.set_scope(text)
            self.assertEqual(self.spawn("manager", "gate-1", "--dry-run").returncode, 0)
            self.log.unlink(missing_ok=True)

    def test_an_unpinned_scope_on_size_is_refused_with_the_team_line_pointer_for_every_role(self):
        self.set_scope("# Scope\n\nsize: M\nqa-b: yes\n")
        for role in ("manager", "dev", "ba", "qa-whitebox"):
            with self.subTest(role=role):
                r = self.spawn(role, "gate-1")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("one `team:` line", r.stderr)
                self.assertIn("size", r.stderr)
                self.assertEqual(self.created(), [])

    def test_the_size_only_home_is_refused_by_the_team_cli_and_by_the_spawn(self):
        """C2: the D1 scaffold is not reachable through `squad-process team` nor `squad-spawn`."""
        self.set_scope("# Scope\n\nsize: L\n")
        t = winlaunch.run_script(BIN / "squad-process", ["team", "--home", str(self.scope)], text=True,
                           encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(t.returncode, 2)
        self.assertIn("one `team:` line", t.stderr)
        r = self.spawn("dev", "gate-1", "--dry-run")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stderr.strip().splitlines()[-1], t.stderr.strip().splitlines()[-1])

    def test_a_bad_or_old_key_team_line_fails_naming_the_line_and_the_token(self):
        for line, token in (("team: ba, nobody", "nobody"), ("team: ba, ba", "ba"), ("team: qa-whitebox", "qa-whitebox"),
                            ("team: qa-b", "qa-b")):
            with self.subTest(line=line):
                self.set_scope(f"# Scope\n\n{line}\n")
                for extra in (("--dry-run",), ()):
                    r = self.spawn("dev", "gate-1", *extra)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn(token, r.stderr)
                    self.assertRegex(r.stderr, r"scope\.md:3")
                    self.assertEqual(self.created(), [])

    def test_a_hostile_team_value_runs_nothing(self):
        marker = self.root / "X"
        for value in (f"qa-white; touch {marker}", f"$(touch {marker})", f"`touch {marker}`",
                      f"qa-white && touch {marker}"):
            with self.subTest(value=value):
                self.set_scope(f"# Scope\n\nteam: {value}\n")
                for role in ("qa-whitebox", "dev"):
                    r = self.spawn(role, "gate-1", "--dry-run")
                    self.assertNotEqual(r.returncode, 0, r.stdout)
                    self.assertFalse(marker.exists())

    def test_the_designer_and_architect_follow_the_team(self):
        self.set_scope("# Scope\n\nteam: designer, architect\n")
        for role, agent in (("designer", "squad:designer"), ("architect", "squad:architect")):
            r = self.spawn(role, "gate-1", "--dry-run")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(f"--agent {agent}", r.stdout)

    def test_a_goal_manager_has_no_team_gate(self):
        r = winlaunch.run_script(SCRIPT, ["manager", "gate-m", "--goal", "g1", "--dry-run"], env=self.env,
                           text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_the_gate_runs_before_the_scope_model_lines(self):
        self.set_scope("# Scope\n\nteam: ba\nmodel dev: bad line\n")
        r = self.spawn("tech-lead", "gate-1", "--dry-run")
        self.assertEqual(r.returncode, 1)  # not on the team: refused before the malformed model line


def toy_runtime_spawn(path, record, name="squad-spawn"):
    """A stub engine: records its arguments and the env that matters, makes nothing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'#!/usr/bin/env bash\necho "{name} $*" >> "{record}"\nexit 0\n', encoding="utf-8")
    path.chmod(0o755)


BASE_SHA = "294957333ee4b2953e1db26e96e297637ed2343c"  # main at 0.5.2, the pinned fixture's engine (AC 20)


class SpawnPinnedTest(_GateBase):
    def pin(self, version, sha="a" * 40, stub=True, line=None):
        """Composed squad pinned to `version`; its runtime folder holds a stub squad-spawn (when `stub`)."""
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        rt = self.squad / "_runtime" / f"{version}-{sha[:12]}"
        (rt / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (rt / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "squad", "version": version}), encoding="utf-8")
        self.record = self.root / "stub.log"
        if stub:
            toy_runtime_spawn(rt / "bin" / "squad-spawn", self.record)
        self.set_scope(f"# Scope\n\ngoal:\ntouches:\nsize: L\nqa-b: yes\n{line or f'plugin: {version} {sha}'}\n")
        return rt

    def calls(self):
        return self.record.read_text(encoding="utf-8").splitlines() if self.record.exists() else []

    def test_pin_0_5_2_hands_off_to_the_pins_own_squad_spawn_with_the_same_arguments(self):
        self.pin("0.5.2")
        r = self.spawn("qa-whitebox", "gate-1", "--title", "t one")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), ["squad-spawn qa-whitebox gate-1 --scope sc1 --prompt go --title t one"])
        self.assertEqual(self.created(), [])  # nothing of the new engine's own

    def test_the_hand_off_drops_task_from_the_args_and_passes_it_as_env(self):  # T7: an old runtime rejects --task
        rt = self.pin("0.5.2")
        (rt / "bin" / "squad-spawn").write_text(
            f'#!/usr/bin/env bash\necho "squad-spawn $* task=${{SQUAD_SPAWN_TASK:-}}" >> "{self.record}"\nexit 0\n', encoding="utf-8")
        r = self.spawn("dev", "gate-1", "--task", "03", "--title", "t")
        self.assertEqual(r.returncode, 0, r.stderr)
        (call,) = self.calls()
        self.assertNotIn("--task", call)
        self.assertTrue(call.endswith("--title t task=03"), call)

    def test_the_hand_off_also_happens_from_an_agent_session_and_for_a_dry_run(self):
        self.pin("0.5.2")
        env = dict(self.env, SQUAD_NAME="t-mgr-sc1", SQUAD_ROLE="manager")
        self.assertEqual(self.spawn("dev", "gate-1", env=env).returncode, 0)
        self.assertEqual(len(self.calls()), 1)
        r = self.spawn("dev", "gate-2", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would hand off to the pinned runtime", r.stdout)
        self.assertEqual(len(self.calls()), 1)

    def test_pin_0_6_0_uses_the_new_gate_and_does_not_hand_off(self):
        self.pin("0.6.0")
        self.set_scope(self.scope_md.read_text(encoding="utf-8").replace("size: L\nqa-b: yes\n", "team: ba\n"))
        r = self.spawn("tech-lead", "gate-1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("is not on the team", r.stderr)
        self.assertEqual(self.calls(), [])
        r = self.spawn("ba", "gate-1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("hand off", r.stdout)
        self.assertEqual(self.calls(), [])

    def test_no_pin_line_takes_the_unpinned_path(self):
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        self.set_scope("# Scope\n\nteam: ba\n")
        r = self.spawn("ba", "gate-1")
        self.assertEqual(r.returncode, 2)  # a composed squad needs a pin; the hand-off is not tried
        self.assertIn("pin", r.stderr)
        self.assertEqual(self.created(), [])
        (self.squad / "process.local.md").unlink()
        (self.squad / "process.md").write_text("x", encoding="utf-8")
        self.assertEqual(self.spawn("ba", "gate-1", "--dry-run").returncode, 0)  # legacy squad: the gate, no pin

    def test_a_malformed_plugin_line_is_refused_naming_the_line(self):
        for bad in ("plugin: 0.5.2", "plugin: 0.5.2 zz", "plugin: 0.5.2 abc def"):
            with self.subTest(bad=bad):
                self.pin("0.5.2", line=bad)
                r = self.spawn("dev", "gate-1")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(bad.split(": ")[1].split()[-1], r.stderr)  # the offending value is named
                self.assertEqual(self.calls(), [])
                self.assertEqual(self.created(), [])

    def test_a_runtime_without_squad_spawn_refuses_with_a_warning_and_creates_nothing(self):
        self.pin("0.5.2", stub=False)
        r = self.spawn("dev", "gate-1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("warning:", r.stderr)
        self.assertIn("no bin/squad-spawn", r.stderr)
        self.assertEqual(self.created(), [])  # no worktree, label or herdr call
        self.assertFalse((self.root / ".worktrees").exists())

    def test_a_dry_run_without_the_pins_squad_spawn_also_warns_and_exits_1(self):
        self.pin("0.5.2", stub=False)
        r = self.spawn("dev", "gate-1", "--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no bin/squad-spawn", r.stderr)
        self.assertNotIn("would hand off", r.stdout)

    def test_a_composed_scope_with_size_and_no_pin_gets_the_converter_pointer_not_the_pin_text(self):
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        self.set_scope("# Scope\n\nname: s\nsize: M\n")
        for extra in ((), ("--dry-run",)):
            r = self.spawn("manager", "gate-1", *extra)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertRegex(r.stderr, r"scope\.md:\d+: old format `size:`")
            self.assertIn("one `team:` line", r.stderr)
            self.assertNotIn("needs a pin", r.stderr)
            self.assertEqual(self.created(), [])

    def test_the_hand_off_happens_once(self):
        """A runtime whose squad-spawn is this very script is not handed to again (no exec loop)."""
        rt = self.pin("0.5.2", stub=False)
        (rt / "bin").mkdir(parents=True)
        (rt / "bin" / "squad-spawn").symlink_to(SCRIPT)
        r = self.spawn("dev", "gate-1")
        self.assertEqual((r.returncode, "one `team:` line" in r.stderr), (2, True))  # the new gate, once
        self.assertEqual(self.created(), [])

    def test_the_pinned_scope_md_is_byte_identical_after_spawn(self):
        self.pin("0.5.2")
        before = self.scope_md.read_bytes()
        self.spawn("dev", "gate-1")
        self.spawn("dev", "gate-2", "--dry-run")
        self.assertEqual(self.scope_md.read_bytes(), before)


class SpawnSkillsTest(_GateBase):
    """skills-base 02: process skills reach the role through `--add-dir`. Composed squad pinned to a runtime that is
    a copy of the plugin's templates plus one plugin skill, `sq-pin`."""

    def setUp(self):
        super().setUp()
        version = self.version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        self.rt = self.squad / "_runtime" / f"{version}-{'a' * 12}"
        for d in (".claude-plugin", "templates"):
            shutil.copytree(ROOT / d, self.rt / d)
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        self.set_scope(f"# Scope\n\ngoal:\ntouches:\nteam: none\nplugin: {version} {'a' * 40}\n")
        self.pset = self.rt / "templates" / "squad" / "skills"
        self.cfg = self.root / "cfg"
        self.env["CLAUDE_CONFIG_DIR"] = str(self.cfg)
        self.folder = self.scope / "roles" / "dev-1.skills"

    def skill(self, folder, name, roles="dev"):
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: d\nsquad-roles: {roles}\n---\nfrom {folder}\n", encoding="utf-8")

    def run_dev(self, *args, user_config=False):
        env = dict(self.env, SQUAD_SPAWN_USER_CONFIG="1") if user_config else self.env
        return winlaunch.run_script(SCRIPT, ["dev", "dev-1", "--scope", "sc1", *args], env=env,
                                    text=True, encoding="utf-8", capture_output=True, timeout=30)

    def delivered(self):
        skills = self.folder / ".claude" / "skills"
        return sorted(p.name for p in skills.iterdir()) if skills.exists() else []

    def start_line(self):
        return [l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("agent start")][-1]

    def test_lean_folder_holds_the_delivered_set_and_the_lean_skills(self):  # AC1, AC5
        self.skill(self.pset, "sq-pin")
        self.skill(self.squad / "skills", "sq-add")
        self.skill(self.squad / "skills", "sq-other", roles="manager")
        self.skill(self.cfg / "skills", "playwright-cli")
        r = self.run_dev()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.delivered(), ["sq-add", "sq-pin"])
        group = self.scope / "roles" / "_lean" / "others"
        self.assertEqual([p.name for p in (group / ".claude" / "skills").iterdir()], ["playwright-cli"])
        self.assertIn(f"--add-dir {group} --add-dir {self.folder}", self.start_line())
        self.skill(self.squad / "skills", "sq-add", roles="manager")
        r = self.run_dev()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.delivered(), ["sq-pin"])

    def test_user_config_gets_the_delivered_set_only_and_no_folder_when_it_is_empty(self):  # AC2, AC3
        self.skill(self.squad / "skills", "sq-add")
        self.skill(self.cfg / "skills", "playwright-cli")
        r = self.run_dev(user_config=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.delivered(), ["sq-add"])
        self.assertIn(f"--add-dir {self.folder}", self.start_line())
        self.assertNotIn("--setting-sources", self.start_line())
        self.skill(self.squad / "skills", "sq-add", roles="none")
        r = self.run_dev(user_config=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("--add-dir", self.start_line())
        self.assertFalse(self.folder.exists())

    def test_a_pin_without_process_skills_delivers_nothing_and_warns_once(self):  # AC4
        shutil.rmtree(self.pset)
        self.skill(self.squad / "skills", "sq-add")
        r = self.run_dev()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.delivered(), [])
        self.assertEqual(r.stderr.count("predates process skills"), 1, r.stderr)

    def test_each_name_clash_warns_once_and_the_spawn_goes_on(self):  # AC6
        self.skill(self.pset, "sq-pin")
        self.skill(self.cfg / "skills", "sq-pin")
        self.skill(self.root / ".claude" / "skills", "sq-pin")
        (self.squad / "settings").mkdir()
        (self.squad / "settings" / "lean.json").write_text('{"skills": ["sq-pin"]}', encoding="utf-8")
        project = f"also exists in {self.root / '.claude' / 'skills'};"
        personal = f"also exists in {self.cfg / 'skills'};"
        for user_config, lean, user in ((False, 1, 0), (True, 0, 1)):
            with self.subTest(user_config=user_config):
                r = self.run_dev(user_config=user_config)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual([r.stderr.count(w) for w in ("user skill 'sq-pin' skipped", project, personal)],
                                 [lean, 1, user], r.stderr)
                self.assertEqual((self.folder / ".claude" / "skills" / "sq-pin" / "SKILL.md")
                                 .read_text(encoding="utf-8").splitlines()[-1], f"from {self.pset}")
                self.assertFalse((self.folder / ".claude" / "skills" / "sq-pin" / "sq-pin").exists())
                self.assertEqual(self.delivered(), ["sq-pin"])

    def test_dry_run_lists_the_names_and_writes_nothing_before_the_runtime_exists(self):  # AC7
        shutil.rmtree(self.rt)
        self.skill(self.squad / "skills", "sq-add")
        before = sorted(self.squad.rglob("*"))
        r = self.run_dev("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would deliver skills: sq-add\n", r.stdout)
        self.assertNotIn("predates", r.stderr)
        self.assertEqual(sorted(self.squad.rglob("*")), before)

    def test_a_refused_spawn_leaves_a_live_agents_folder_alone(self):  # AC10
        self.skill(self.pset, "sq-pin")
        (self.folder / "kept").mkdir(parents=True)
        self.env["LIVE"] = "dev-1"
        r = self.run_dev()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("already live", r.stderr)
        self.assertEqual([p.name for p in self.folder.rglob("*")], ["kept"])

    def test_a_refused_skill_exits_2_before_any_label_or_herdr_call(self):  # T1 (C1)
        self.skill(self.squad / "skills", "sq-gone")
        text = (self.squad / "skills" / "sq-gone" / "SKILL.md").read_text(encoding="utf-8")
        (self.squad / "skills" / "sq-gone" / "SKILL.md").write_text(
            text.replace("squad-roles", "squad-base: 00000000\nsquad-roles"), encoding="utf-8")
        r = self.run_dev()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("sq-gone: orphan", r.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.scope / "labels").exists())
        self.assertFalse(self.folder.exists())

    def stale_override(self):
        """Plugin skill `sq-pin` plus a squad copy whose squad-base is not the plugin hash."""
        self.skill(self.pset, "sq-pin")
        self.skill(self.squad / "skills", "sq-pin")
        md = self.squad / "skills" / "sq-pin" / "SKILL.md"
        md.write_text(md.read_text(encoding="utf-8").replace("squad-roles", "squad-base: 00000000\nsquad-roles"),
                      encoding="utf-8")
        return md

    def upgrade(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "bin" / "squad-process"), "upgrade", *args,
                               "--squad-dir", str(self.squad), "--plugin-root", str(self.rt),
                               "--old-root", str(self.rt), "--new-pin", f"{self.version} {'a' * 40}"],
                              env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30)

    def test_a_stale_override_refuses_the_spawn_and_upgrade_lists_it_then_keep_delivers_it(self):  # 06 AC1, AC3, AC4
        md = self.stale_override()
        r = self.run_dev()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("sq-pin: stale squad copy", r.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.scope / "labels").exists())
        self.assertFalse(self.folder.exists())
        c = self.upgrade("--check")
        self.assertIn("sq-pin", c.stdout + c.stderr)
        self.assertIn("stale", c.stdout + c.stderr)
        a = self.upgrade("--apply", "--resolve", "sq-pin=keep", "--yes")
        self.assertEqual(a.returncode, 0, a.stdout + a.stderr)
        r = self.run_dev()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.delivered(), ["sq-pin"])
        self.assertEqual((self.folder / ".claude" / "skills" / "sq-pin" / "SKILL.md")
                         .read_text(encoding="utf-8").splitlines()[-1], f"from {md.parent.parent}")


@unittest.skipUnless(subprocess.run(["git", "cat-file", "-e", BASE_SHA], capture_output=True).returncode == 0,
                     "base sha 2949573 not in this repository")
class PinnedBaseEngineTest(_GateBase):
    """AC 20 end to end: the pin is the real 0.5.2 engine (git archive of the base sha); the spawn runs it, and
    the composed rules equal what that engine composes on its own (a golden made from the base sha, not by hand)."""

    def test_the_pins_engine_composes_the_scope_and_scope_md_is_unchanged(self):
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        rt = self.squad / "_runtime" / f"0.5.2-{BASE_SHA[:12]}"
        rt.mkdir(parents=True)
        tar = subprocess.run(["git", "archive", "--format=tar", BASE_SHA], cwd=SCRIPT.parent.parent, capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", str(rt)], input=tar.stdout, check=True)
        self.set_scope(f"# Scope\n\ngoal:\ntouches:\nsize: L\nqa-b: yes\nplugin: 0.5.2 {BASE_SHA}\n")
        before = self.scope_md.read_bytes()
        now = "2026-10-27T00:00:00Z"
        golden = winlaunch.run_script(rt / "bin" / "squad-process", ["compose", "dev", "--home", str(self.scope), "--agent", "gate-1", "--squad-dir", str(self.squad), "--plugin-root", str(rt), "--now", now],
                                text=True, encoding="utf-8", capture_output=True, timeout=60)
        self.assertEqual(golden.returncode, 0, golden.stderr)
        r = self.spawn("dev", "gate-1", env=dict(self.env, SQUAD_COMPOSE_NOW=now))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.scope / "roles" / "gate-1.rules.md").read_text(encoding="utf-8"), golden.stdout)
        self.assertEqual(self.scope_md.read_bytes(), before)


OLD_PIN_SHA = "c8ea7a816fd6521ec9896f3ce10102f4d6021f7a"  # 0.11.8: knows only token-coach


class SpawnCoachNameTest(_GateBase):
    """ADR 0041: a spawn names the Coach as its plugin root knows it; both typed names work through 0.12.x."""

    def pin(self, old):
        """Composed squad pinned to a runtime: an archive of 0.11.8 (old) or a copy of this plugin."""
        (self.squad / "process.local.md").write_text("", encoding="utf-8")
        if old:
            version, sha = "0.11.8", OLD_PIN_SHA
            rt = self.squad / "_runtime" / f"{version}-{sha[:12]}"
            rt.mkdir(parents=True)
            tar = subprocess.run(["git", "archive", "--format=tar", sha], cwd=ROOT, capture_output=True, check=True)
            subprocess.run(["tar", "-x", "-C", str(rt)], input=tar.stdout, check=True)
        else:
            version, sha = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"], "a" * 40
            rt = self.squad / "_runtime" / f"{version}-{sha[:12]}"
            for d in (".claude-plugin", "templates", "agents"):
                shutil.copytree(ROOT / d, rt / d)
        self.set_scope(f"# Scope\n\ngoal:\ntouches:\nteam: none\nplugin: {version} {sha}\n")
        return rt

    def coach(self, typed, *args, name="coach-1"):
        return winlaunch.run_script(SCRIPT, [typed, name, "--scope", "sc1", "--prompt", "go", *args], env=self.env,
                                    text=True, encoding="utf-8", capture_output=True, timeout=60)

    def start_line(self):
        return [l for l in self.log.read_text(encoding="utf-8").splitlines() if l.startswith("agent start")][-1]

    def test_a_new_pin_starts_process_coach_under_both_names_and_only_the_old_one_prints_the_notice(self):  # AC2
        self.pin(old=False)
        for typed in ("process-coach", "token-coach"):
            with self.subTest(typed=typed):
                r = self.coach(typed, "--dry-run")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("--agent squad:process-coach", r.stdout)
                self.assertEqual("token-coach is removed no earlier than 0.13.0" in r.stderr, typed == "token-coach")

    def test_an_old_pin_gets_its_own_token_coach_card_rules_and_settings_under_both_names(self):  # AC3, R7 older pin
        rt = self.pin(old=True)
        (self.squad / "settings").mkdir()
        (self.squad / "settings" / "token-coach.local.json").write_text(
            json.dumps({"permissions": {"allow": ["Bash(marker-old-coach:*)"]}}), encoding="utf-8")
        for typed in ("process-coach", "token-coach"):
            with self.subTest(typed=typed):
                r = self.coach(typed, name=f"coach-{typed[:3]}")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads(r.stdout)["role"], "token-coach")
                self.assertNotIn("removed no earlier", r.stderr)
                start = self.start_line()
                self.assertIn("--agent squad:token-coach", start)
                self.assertIn(f"--plugin-dir {rt}", start)
                home = self.scope / "roles"
                self.assertIn("ITER-7", (home / f"coach-{typed[:3]}.rules.md").read_text(encoding="utf-8"))
                self.assertIn("marker-old-coach", (home / f"coach-{typed[:3]}.settings.json").read_text(encoding="utf-8"))
                self.assertIn(f"coach-{typed[:3]}", (self.scope / "roster.md").read_text(encoding="utf-8"))
        self.assertNotIn("process-coach", (self.scope / "roster.md").read_text(encoding="utf-8"))

    def test_either_settings_file_gives_the_coach_its_allow_entries_and_its_own_name_wins(self):  # AC7
        self.pin(old=False)
        sd = self.squad / "settings"
        sd.mkdir()
        (sd / "token-coach.local.json").write_text(json.dumps({"permissions": {"allow": ["Bash(from-old:*)"]}}), encoding="utf-8")
        r = self.coach("process-coach")
        self.assertEqual(r.returncode, 0, r.stderr)
        eff = (self.scope / "roles" / "coach-1.settings.json").read_text(encoding="utf-8")
        self.assertIn("from-old", eff)
        (sd / "process-coach.local.json").write_text(json.dumps({"permissions": {"allow": ["Bash(from-new:*)"]}}), encoding="utf-8")
        r = self.coach("token-coach", name="coach-2")
        self.assertEqual(r.returncode, 0, r.stderr)
        eff = (self.scope / "roles" / "coach-2.settings.json").read_text(encoding="utf-8")
        self.assertIn("from-new", eff)
        self.assertNotIn("from-old", eff)

    def test_scope_md_model_line_sets_the_coach_model_under_either_name(self):  # AC8
        self.pin(old=False)
        for typed in ("token-coach", "process-coach"):
            with self.subTest(typed=typed):
                text = self.scope_md.read_text(encoding="utf-8")
                self.set_scope(re.sub(r"(?m)^model .*\n", "", text) + f"model {typed}: sonnet low\n")
                r = self.coach("process-coach", "--dry-run")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("--model sonnet --effort low", r.stdout)


PATH_HERDR = r"""#!/usr/bin/env bash
[[ "$1 $2" == "agent get" ]] && { echo '{"error":{"code":"agent_not_found"}}'; exit 1; }
[[ "$1 $2" == "tab create" ]] || exit 0
printf '%s\n' "$@" > "$HERDR_ARGV"
echo "$PATH" > "$HERDR_CALLER_PATH"
echo '{"result":{"root_pane":{"pane_id":"p1"},"tab":{"tab_id":"t1"}}}'
exit 0
"""


class SpawnRuntimePathEnvTest(unittest.TestCase):
    """The `PATH=` env sent to `herdr tab create`: the pinned runtime's bin dir in POSIX form (herdr is a native exe on
    Windows; a `C:` + backslash or `C:/` segment in a colon list makes the new shell's PATH unusable)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.squad = scoped_squad(self.root)
        (self.squad / "process.local.md").write_text("", encoding="utf-8")  # composed
        self.plugin = self.root / "plugin"  # a copy of bin/ whose squad-process is a stub: the runtime is ours
        shutil.copytree(BIN, self.plugin / "bin", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "templates", self.plugin / "templates")
        stub = self.plugin / "bin" / "squad-process"
        stub.write_text('#!/usr/bin/env bash\ncase $1 in\n  runtime) printf "%s\\n" "$STUB_RUNTIME" ;;\n'
                        '  compose) while [[ $# -gt 0 ]]; do [[ $1 == --out ]] && : > "$2"; shift; done ;;\n'
                        '  *) ;;\nesac\nexit 0\n', encoding="utf-8")
        stub.chmod(0o755)
        self.fake = self.root / "fakebin"
        self.fake.mkdir()
        self.write_exe("herdr", PATH_HERDR)
        self.argv, self.caller = self.root / "argv.txt", self.root / "caller_path.txt"
        self.env = clean_env()
        self.env.update(HERDR_ENV="1", SQUAD_DIR=str(self.squad), HERDR_ARGV=str(self.argv),
                        HERDR_CALLER_PATH=str(self.caller), PATH=f"{self.fake}:{os.environ['PATH']}")

    def write_exe(self, name, text):
        (self.fake / name).write_text(text, encoding="utf-8", newline="\n")
        (self.fake / name).chmod(0o755)

    def spawn(self, runtime):
        self.env["STUB_RUNTIME"] = runtime
        script = self.plugin / "bin" / "squad-spawn"
        r = winlaunch.run_script(script, ["dev", "pa-1", "--scope", "sc1", "--prompt", "go"],
                                 env=self.env, text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        path_args = [a for a in self.argv.read_text(encoding="utf-8").splitlines() if a.startswith("PATH=")]
        self.assertEqual(len(path_args), 1, path_args)
        return path_args[0], self.caller.read_text(encoding="utf-8").strip()

    CYGPATH = r"""#!/usr/bin/env bash
[[ $1 == -u ]] && shift
p=${1//\\//}
[[ $p =~ ^([A-Za-z]):(.*)$ ]] && p=/${BASH_REMATCH[1],,}${BASH_REMATCH[2]}
printf '%s\n' "$p"
"""

    def test_a_windows_form_runtime_reaches_herdr_as_a_posix_path_before_the_callers_path(self):
        self.write_exe("cygpath", self.CYGPATH)
        arg, caller = self.spawn(r"C:\Users\me\sq\_runtime\0.6.3-aaaaaaaaaaaa")
        self.assertEqual(arg, f"PATH=/c/Users/me/sq/_runtime/0.6.3-aaaaaaaaaaaa/bin:{caller}")
        self.assertNotRegex(arg[len("PATH="):].removesuffix(caller), r"[A-Za-z]:[\\/]")

    def test_a_posix_runtime_is_passed_unchanged(self):
        arg, caller = self.spawn("/opt/rt/0.6.3-aaaaaaaaaaaa")  # no cygpath on Linux; on Windows cygpath keeps a POSIX path
        self.assertEqual(arg, f"PATH=/opt/rt/0.6.3-aaaaaaaaaaaa/bin:{caller}")

    def test_a_failing_cygpath_leaves_the_runtime_unchanged(self):
        self.write_exe("cygpath", "#!/usr/bin/env bash\nexit 1\n")
        arg, caller = self.spawn("/opt/rt/0.6.3-aaaaaaaaaaaa")
        self.assertEqual(arg, f"PATH=/opt/rt/0.6.3-aaaaaaaaaaaa/bin:{caller}")


if __name__ == "__main__":
    unittest.main()
