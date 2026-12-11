"""bin/squad-lazy-hook: first prompt of a lazily respawned session (warmcache 02).
Input shape: the common hook field `session_id`, as in tests/fixtures/squad-notify/subagent-stop.json (a real capture)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "bin" / "squad-lazy-hook"
SID = "7d38e90b-9c3f-4a23-84c1-cd946ae0f1aa"


class HookCase(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.home = Path(self._t.name).resolve()
        (self.home / "roles").mkdir()
        self.marker = self.home / "roles" / "dev-1.lazy"

    def run_hook(self, sid, **extra):
        env = {k: v for k, v in os.environ.items() if k not in ("SCOPE_DIR", "GOAL_DIR", "SQUAD_DIR")}
        env.update(SCOPE_DIR=str(self.home), SQUAD_NAME="dev-1", **extra)
        stdin = json.dumps({"session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": "hi"})
        r = subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout


class LazyHookTest(HookCase):
    def test_matching_session_gets_text_and_marker_goes(self):
        self.marker.write_text(SID + "\n")
        out = json.loads(self.run_hook(SID))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "UserPromptSubmit")
        self.assertIn(str(self.home / "roles" / "dev-1.notes.md"), out["additionalContext"])
        self.assertIn(str(self.home / "roles" / "dev-1.rules.md"), out["additionalContext"])
        self.assertIn("read no other rule file. Read the data files", out["additionalContext"])
        self.assertFalse(self.marker.exists())

    def test_other_session_or_no_marker_is_silent_and_keeps_marker(self):
        self.assertEqual(self.run_hook(SID), "")
        self.marker.write_text(SID + "\n")
        self.assertEqual(self.run_hook("old-session"), "")
        self.assertEqual(self.marker.read_text(), SID + "\n")

    def test_second_prompt_is_silent(self):
        self.marker.write_text(SID + "\n")
        self.assertNotEqual(self.run_hook(SID), "")
        self.assertEqual(self.run_hook(SID), "")


NOTES_MTIME = 1_800_000_000.0


def iso(offset):
    return datetime.fromtimestamp(NOTES_MTIME + offset, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def rec(offset, to="dev-1", frm="tl", text="hello"):
    return json.dumps({"ts": iso(offset), "from": frm, "to": to, "text": text})


class MissedMessagesTest(HookCase):
    def setUp(self):
        super().setUp()
        self.marker.write_text(SID + "\n")
        self.notes = self.home / "roles" / "dev-1.notes.md"
        self.notes.write_text("notes")
        os.utime(self.notes, (NOTES_MTIME, NOTES_MTIME))

    def context(self, **extra):
        return json.loads(self.run_hook(SID, **extra))["hookSpecificOutput"]["additionalContext"]

    def test_listed_after_and_just_before_notes_not_others(self):
        (self.home / "messages.jsonl").write_text("\n".join([
            rec(-600, text="too old"),
            rec(-60, frm="qa", text="HANDIN 3: sha abc"),
            rec(5, to="dev-1 [ref]", text="x" * 300),
            rec(6, to="dev-2", text="other agent"),
        ]) + "\n")
        ctx = self.context()
        self.assertIn("%s qa: HANDIN 3: sha abc" % iso(-60), ctx)
        self.assertIn("%s tl: %s\n" % (iso(5), "x" * 200), ctx + "\n")
        self.assertNotIn("x" * 201, ctx)
        self.assertLess(ctx.index(iso(-60)), ctx.index(iso(5)))
        for gone in ("too old", "other agent"):
            self.assertNotIn(gone, ctx)
        self.assertTrue(ctx.endswith("Then answer this message."))

    def test_ten_newest_and_goal_home(self):
        goal = self.home / "goal"
        goal.mkdir()
        (self.home / "messages.jsonl").write_text("\n".join(rec(i * 2, text="m%d" % i) for i in range(8)) + "\n")
        (goal / "messages.jsonl").write_text("\n".join(rec(i * 2 + 1, text="g%d" % i) for i in range(8)) + "\n")
        ctx = self.context(GOAL_DIR=str(goal))
        lines = [l for l in ctx.splitlines() if " tl: " in l]
        self.assertEqual(len(lines), 10)
        self.assertTrue(lines[-1].endswith("g7"))
        self.assertNotIn(" tl: m0", ctx)

    def test_no_file_bad_line_or_no_notes_still_prints_instruction(self):
        self.assertIn("read your notes", self.context())
        self.marker.write_text(SID + "\n")
        (self.home / "messages.jsonl").write_text("not json\n" + rec(1, text="ok") + "\n[1]\n")
        self.assertIn("tl: ok", self.context())
        self.marker.write_text(SID + "\n")
        self.notes.unlink()
        ctx = self.context()
        self.assertIn("read your notes", ctx)
        self.assertNotIn("Messages to you", ctx)


if __name__ == "__main__":
    unittest.main()
