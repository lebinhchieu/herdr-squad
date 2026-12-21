"""squad-merge-check: one verdict path per test (ticket 04 T5), read-only proof (T1), exit codes (T2), injection (T7)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from squadtest import BIN, GIT_ENV, clean_env, git

sys.path.insert(0, str(BIN))
sys.dont_write_bytecode = True
import squadtask  # noqa: E402
import squadmergecheck  # noqa: E402

TOOL = BIN / "squad-merge-check"
BR = "squad/plugin/s1/dev"
ROSTER = """| Agent | Role | Scope | Owns | Status | Session |
| --- | --- | --- | --- | --- | --- |
| qaw | qa-whitebox | s1 | x | live | c |
| qab | qa-blackbox | s1 | x | live | c |
| dev | dev | s1 |  | live | f |
"""


class MergeCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo, self.sd = root / "repo", root / "squad"
        self.home = self.sd / "scopes" / "s1"
        self.home.mkdir(parents=True)
        (self.home / "scope.md").write_text("x\n", encoding="utf-8")
        (self.home / "roster.md").write_text(ROSTER, encoding="utf-8")
        self.repo.mkdir()
        g = self.g
        g("init", "-q", "-b", "main")
        (self.repo / "tests").mkdir()
        (self.repo / "tests" / "test_a.py").write_text("uses libx\n", encoding="utf-8")
        (self.repo / "libx").write_text("1", encoding="utf-8")
        (self.repo / "other").write_text("1", encoding="utf-8")
        g("add", "-A")
        g("commit", "-q", "-m", "base")
        g("checkout", "-q", "-b", BR)
        (self.repo / "libx").write_text("branch", encoding="utf-8")
        (self.repo / "t05.md").write_text("ticket", encoding="utf-8")
        g("add", "-A")
        g("commit", "-q", "-m", "work")
        self.sha = g("rev-parse", "HEAD")
        g("checkout", "-q", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def in_repo(self):  # squadmergecheck.git runs in the current directory
        old = os.getcwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, old)

    def g(self, *a):
        return git(*a, cwd=self.repo)

    def passed(self, sha=None, qab=True):
        sha = sha or self.sha
        squadtask.record(self.home, "05", "claim", by="dev", branch=BR)
        squadtask.record(self.home, "05", "handin", by="dev", sha=sha, branch=BR)
        squadtask.record(self.home, "05", "pass", by="qaw", slot="qaw", sha=sha)
        if qab:
            squadtask.record(self.home, "05", "pass", by="qab", slot="qab", sha=sha)

    def run_tool(self, *args):
        env = clean_env(SCOPE_DIR=str(self.home), **GIT_ENV)
        r = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.repo, capture_output=True, text=True, env=env)
        return r.returncode, r.stdout, r.stderr

    def test_ok_main_moved_no_shared_file_and_read_only(self):  # AC4 ok, MRG-6 note, T1, T7 untracked warns
        self.passed()
        (self.repo / "other").write_text("2", encoding="utf-8")
        self.g("commit", "-q", "-am", "main moves")
        (self.repo / "stray.txt").write_text("x", encoding="utf-8")
        before = (self.g("rev-parse", "HEAD"), self.g("for-each-ref"), self.g("status", "--porcelain"))
        code, out, err = self.run_tool(BR)
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(before, (self.g("rev-parse", "HEAD"), self.g("for-each-ref"), self.g("status", "--porcelain")))
        self.assertEqual(self.g("branch", "--show-current"), "main")
        self.assertIn("main-related: main moved, 1 files, none related", out)
        self.assertIn("warning: untracked file outside .claude/squads/: stray.txt", out)
        self.assertEqual(out.splitlines()[-1], "VERDICT: ok")
        self.assertIn("## MRG-2", out)  # 10: the merge-phase rules print before the verdict

    def test_a_broken_rules_reader_still_gives_the_verdict_and_exit_code(self):  # 10 T5
        self.passed()
        (self.home / "scope.md").write_text("size: M\n", encoding="utf-8")  # old format: the rules reader refuses it
        code, out, _ = self.run_tool(BR)
        self.assertEqual(code, 0, out)
        self.assertIn("merge rules: squad-process phase merge --home", out)
        self.assertNotIn("## MRG-2", out)
        self.assertEqual(out.splitlines()[-1], "VERDICT: ok")

    def test_no_qa_team_evidence_pass_is_ok_and_a_rule_id_row_is_no_ticket(self):  # 15 AC3
        hdr = "| Agent | Role | Scope | Owns | Status | Session |\n| --- | --- | --- | --- | --- | --- |\n"
        (self.home / "roster.md").write_text(hdr + "| qaw | qa-whitebox | s1 | x | retired | c |\n"
                                             "| qab | qa-blackbox | s1 | x | retired | d |\n", encoding="utf-8")
        (self.home / "scope.md").write_text("team: tech-lead, designer\n", encoding="utf-8")
        squadtask.record(self.home, "05", "claim", by="dev", branch=BR)
        squadtask.record(self.home, "05", "handin", by="dev", sha=self.sha, branch=BR)
        squadtask.record(self.home, "05", "pass", by="hook", slot="evidence", sha=self.sha)
        squadtask.record(self.home, "SQ-10", "handin", by="dev", sha=self.sha, branch=BR)  # an old rule-id row
        code, out, err = self.run_tool(BR)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("[evidence=PASS]", out)
        self.assertNotIn("SQ-10", out)
        self.assertEqual(out.splitlines()[-1], "VERDICT: ok")

    def test_dirty_root_refuses(self):
        self.passed()
        (self.repo / "other").write_text("dirty", encoding="utf-8")
        code, out, _ = self.run_tool(BR)
        self.assertEqual(code, 1)
        self.assertIn("dirty: yes", out)
        self.assertIn("refuse: project root has uncommitted changes", out.splitlines()[-1])

    def test_sha_not_passed_refuses(self):
        self.passed(qab=False)  # one checker only
        code, out, _ = self.run_tool(BR)
        self.assertEqual(code, 1)
        self.assertIn("sha not passed by every checker", out.splitlines()[-1])
        code, out, _ = self.run_tool(self.sha[:9], "--base", "main")  # a sha no task knows
        self.assertEqual(code, 1)

    def test_main_moved_with_related_files_refuses(self):
        self.passed()
        (self.repo / "libx").write_text("main edit", encoding="utf-8")
        self.g("commit", "-q", "-am", "main touches libx")
        code, out, _ = self.run_tool(BR)
        self.assertEqual(code, 1)
        self.assertIn("main-related: shared files ['libx']", out)
        self.assertIn("a Developer merges main first", out.splitlines()[-1])

    def test_main_moved_shared_test_hit_only_refuses(self):  # MRG-6: no shared file, one test mentions both
        self.passed()
        (self.repo / "tests" / "test_a.py").write_text("uses libx and other\n", encoding="utf-8")
        self.g("commit", "-q", "-am", "test mentions other")
        (self.repo / "other").write_text("2", encoding="utf-8")
        self.g("commit", "-q", "-am", "main edits other")
        code, out, _ = self.run_tool(BR)
        self.assertEqual(code, 1, out)
        self.assertIn("shared test hits", out)

    def test_evidence_only_commit_after_pass_is_ok(self):  # MRG-2
        self.passed()
        self.g("checkout", "-q", BR)
        (self.repo / "t05").mkdir()
        (self.repo / "t05" / "evidence.md").write_text("e", encoding="utf-8")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "evidence")
        ev = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        code, out, _ = self.run_tool(ev)
        self.assertEqual(code, 0, out)
        self.assertIn("evidence-only", out)
        # a code commit after the pass is not
        self.g("checkout", "-q", BR)
        (self.repo / "libx").write_text("later", encoding="utf-8")
        self.g("commit", "-q", "-am", "code")
        self.g("checkout", "-q", "main")
        self.assertEqual(self.run_tool(BR)[0], 1)

    def test_evidence_path_table(self):  # 14 AC1: same table as test_squad_evidence
        self.in_repo()
        stem = "t05"
        for p in (stem + "/evidence.md", stem + "/img/a.png", stem + "/checks.md", stem + "/pane-states.txt",
                  stem + "/sub/x.md", stem + ".evidence/x"):
            self.assertTrue(squadmergecheck.is_evidence_path(self.sha, p), p)
        for p in (stem + "x/a.md", stem + ".md", "other/checks.md", "bin/x.py", "t06/evidence.md"):
            self.assertFalse(squadmergecheck.is_evidence_path(self.sha, p), p)

    def test_evidence_commit_with_checks_and_pane_states_is_evidence_only(self):  # 14 AC2
        self.g("checkout", "-q", BR)
        (self.repo / "t05").mkdir()
        for n in ("evidence.md", "checks.md", "pane-states.txt"):
            (self.repo / "t05" / n).write_text("e", encoding="utf-8")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "evidence")
        ev = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        self.in_repo()
        self.assertTrue(squadmergecheck.evidence_only(self.sha, ev))

    def test_no_merge_base_refuses(self):  # fail closed (QAW follow-up)
        self.passed()
        self.g("checkout", "-q", "--orphan", "other")
        self.g("commit", "-q", "--allow-empty", "-m", "unrelated")
        self.g("checkout", "-q", "main")
        code, out, _ = self.run_tool(BR, "--base", "other")
        self.assertEqual(code, 1, out)
        self.assertIn("no merge base", out.splitlines()[-1])

    def test_usage_errors_and_no_injection(self):  # T2, T7
        for args in ([], ["--nope"], ["nosuchref"], ["x;touch pwned"], ["--base"]):
            code, out, err = self.run_tool(*args)
            self.assertEqual(code, 2, args)
            self.assertNotIn("Traceback", err)
        self.assertFalse((self.repo / "pwned").exists())
        self.assertFalse((self.repo / "y").exists())


if __name__ == "__main__":
    unittest.main()


class MergeGate(unittest.TestCase):
    """squad-merge-gate (evaluation ticket 03): the Manager's `git merge` needs a sha squad-merge-check accepts."""
    setUp, tearDown, g, passed = MergeCheck.setUp, MergeCheck.tearDown, MergeCheck.g, MergeCheck.passed

    def gate(self, cmd, role="manager", cwd=None, scope=True):
        env = clean_env(SQUAD_ROLE=role, SQUAD_NAME="mgr", **GIT_ENV)
        if scope:
            env["SCOPE_DIR"] = str(self.home)
        payload = {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(cwd or self.repo), "session_id": "x"}
        r = subprocess.run([sys.executable, str(BIN / "squad-merge-gate")], input=json.dumps(payload), capture_output=True,
                           text=True, encoding="utf-8", env=env, cwd=str(cwd or self.repo))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if r.stdout.strip() else None

    def test_a_passed_sha_merges_and_a_not_passed_one_is_refused(self):
        self.passed(qab=False)
        why = self.gate("git merge --no-ff -m 'merge 05' %s" % BR)
        self.assertIn("refused [MRG-2]", why)
        self.assertIn("VERDICT: refuse", why)
        squadtask.record(self.home, "05", "pass", by="qab", slot="qab", sha=self.sha)
        self.assertIsNone(self.gate("cd %s && git merge --no-ff %s" % (self.repo, BR), cwd=self.repo.parent))

    def test_abort_other_roles_worktrees_and_no_scope(self):
        self.assertIsNone(self.gate("git merge --abort"))
        self.assertIsNone(self.gate("git merge %s" % BR, role="dev"))
        wt = self.repo.parent / "wt"
        self.g("worktree", "add", "-q", "-b", "side", str(wt))
        self.assertIsNone(self.gate("git merge %s" % BR, cwd=wt))  # SAFE-1: a merge inside a worktree branch
        self.assertIn("no scope home", self.gate("git merge %s" % BR, scope=False))  # cannot check: refused
        self.assertIn("name the branch or sha", self.gate("git merge"))
