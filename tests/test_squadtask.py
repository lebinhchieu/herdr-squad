"""squadtask: the one writer of ticket state events (store, fold, checkers, warnings W1-W8, hook entry, CLI)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from squadtest import BIN

sys.path.insert(0, str(BIN))
sys.dont_write_bytecode = True
import squadledger  # noqa: E402
import squadtask  # noqa: E402

CLI = BIN / "squad-task"
# Real messages from the repo's own scopes (REV-4): HANDIN `..sha`, HANDIN `commit sha`, PASS naming a sha, FAIL naming a sha.
H_RANGE = {"from": "plugin-dev-watchdog-2", "to": "plugin-qab-watchdog", "type": "HANDIN", "task": "03",
           "text": "HANDIN 03: diff check 90dbd7c..148a5f9. One line in bin/squad-watchdog (read of /proc/version gets encoding)."}
H_COMMIT = {"from": "plugin-dev-watchdog-2", "to": "plugin-qaw-watchdog", "type": "HANDIN", "task": "03",
            "text": "HANDIN 03: branch squad/plugin/watchdog/plugin-dev-watchdog-2, commit 148a5f9. Fix for your FAIL."}
P_SHA = {"from": "plugin-qab-cleanup", "to": "plugin-dev-cleanup-2", "type": "PASS", "task": "03",
         "text": "PASS 03: sha 09ab86f, no observable CLI change vs main."}
F_SHA = {"from": "plugin-mgr-process-audit", "to": "plugin-dev-process-audit-6", "type": "FAIL", "task": "06",
         "text": "FAIL 06: one finding, AC4 evidence. The screenshots were made at 1b59666; 210876f changed palette."}
P_IDLE = {"from": "qab", "to": "dev", "type": "PASS", "task": "03", "text": "PASS 03"}  # idle case: no sha at all
ROSTER = """| Agent | Role | Scope | Owns | Status | Session |
| --- | --- | --- | --- | --- | --- |
| mgr | manager | s1 |  | live | a |
| tl | team-lead | s1 | plan | live | b |
| qaw | qa-whitebox | s1 | x | live | c |
| qab | qa-blackbox | s1 | x | live | d |
| qaold | qa-blackbox | s1 | x | retired | e |
| dev | dev | s1 |  | live | f |
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sd = Path(self.tmp.name)
        self.home = self.sd / "scopes" / "s1"
        (self.home / "tasks").mkdir(parents=True)
        (self.home / "scope.md").write_text("team: ba, team-lead, qa-white, qa-black\n", encoding="utf-8")
        (self.home / "roster.md").write_text(ROSTER, encoding="utf-8")
        self.ticket(1, "Blocked by: none")
        self.ticket(2, "Blocked by: 01")

    def tearDown(self):
        self.tmp.cleanup()

    def ticket(self, n, line, status="Status: ready-for-agent"):
        (self.home / "tasks" / ("ticket-%02d-x.md" % n)).write_text("# %02d x\n\n%s\n%s\n" % (n, status, line), encoding="utf-8")

    def rec(self, nn, ev, **kw):
        return squadtask.record(self.home, nn, ev, **kw)

    def events(self):
        return squadtask.read_events(self.sd, "s1")

    def state(self, nn="01"):
        return squadtask.fold(self.events()).get(squadledger.key(nn))

    def passes(self, nn="01", sha="aaaaaaa"):
        self.rec(nn, "handin", by="dev", sha=sha)
        for slot in ("qaw", "qab"):
            self.rec(nn, "pass", by=slot, slot=slot)


class CheckersAndWords(Base):
    def test_checkers_and_slots(self):  # T8, T24
        c = squadtask.checkers(self.home)
        self.assertEqual(c, {"qa": ["qaw", "qab"]})  # retired QA left out while a QA is live
        self.assertEqual(squadtask.slots(c), ["qaw", "qab"])
        rows = "| Agent | Role | Scope | Owns | Status | Session |\n| --- | --- | --- | --- | --- | --- |\n"
        (self.home / "roster.md").write_text(rows + "| qaold | qa-blackbox | s1 | x | retired | e |\n", encoding="utf-8")
        self.assertEqual(squadtask.checkers(self.home), {"qa": ["qaold"]})  # all retired: still the slots, M not 0
        (self.home / "roster.md").write_text(rows + "| dev | dev | s1 |  | live | f |\n", encoding="utf-8")
        c = squadtask.checkers(self.home)
        self.assertEqual((c, squadtask.slots(c)), ({"qa": []}, ["evidence"]))

    def test_checkers_of_a_team_without_qa_ignore_retired_rows(self):  # 15 AC1: only retired QA rows, team decides
        hdr = "| Agent | Role | Scope | Owns | Status | Session |\n| --- | --- | --- | --- | --- | --- |\n"
        (self.home / "roster.md").write_text(hdr + "| qaw | qa-whitebox | s1 | x | retired | c |\n"
                                             "| qab | qa-blackbox | s1 | x | retired | d |\n", encoding="utf-8")
        for team, want in (("tech-lead, designer", []), ("none", []), ("qa-white", ["qaw", "qab"]),
                           ("ba, qa-black", ["qaw", "qab"]), ("", ["qaw", "qab"]), ("bogus", ["qaw", "qab"])):
            (self.home / "scope.md").write_text(("team: %s\n" % team) if team else "x\n", encoding="utf-8")
            c = squadtask.checkers(self.home)
            self.assertEqual(c, {"qa": want}, team)
            self.assertEqual(squadtask.slots(c), want or ["evidence"], team)
        (self.home / "scope.md").write_text("team: tech-lead\n", encoding="utf-8")  # a live QA row still wins
        (self.home / "roster.md").write_text(hdr + "| qab | qa-blackbox | s1 | x | live | d |\n", encoding="utf-8")
        self.assertEqual(squadtask.checkers(self.home), {"qa": ["qab"]})

    def test_words_and_label_table(self):  # states.md s2 precedence, s5 label table
        c = squadtask.checkers(self.home)
        self.assertEqual({k: squadtask.word(None, c, (), k) for k in squadtask.LABELS},
                         {"needs-triage": "todo", "needs-info": "todo", "ready-for-agent": "todo", "ready-for-human": "todo",
                          "claimed": "in progress", "done": "passed", "wontfix": "wontfix"})
        self.assertEqual(squadtask.word(None, c, ["01"], "ready-for-agent"), "blocked")
        self.rec("01", "claim", by="dev")
        self.assertEqual(squadtask.word(self.state(), c), "in progress")
        self.rec("01", "handin", by="dev", sha="aaaaaaa")
        self.assertEqual(squadtask.word(self.state(), c), "checking, 0 of 2 PASS")
        self.rec("01", "fail", by="qaw", slot="qaw")
        self.assertEqual(squadtask.word(self.state(), c), "returned")
        self.rec("01", "blocked", by="dev", why="stuck")
        self.assertEqual(squadtask.word(self.state(), c), "blocked")  # a BLOCKED message beats returned
        self.rec("01", "decision", by="tl")
        self.rec("01", "handin", by="dev", sha="bbbbbbb")
        for s in ("qaw", "qab"):
            self.rec("01", "pass", by=s, slot=s)
        self.assertEqual(squadtask.word(self.state(), c), "passed")
        self.rec("01", "merged", by="mgr", sha="cccccc1")
        self.assertEqual(squadtask.word(self.state(), c), "merged")


class Warnings(Base):
    def test_w1_to_w8_each_returns_text_and_still_writes(self):  # T6; AC8 is the W1 row
        def last(ev):
            return self.events()[-1]["ev"] == ev
        _, w = self.rec("02", "claim", by="dev-a")  # 02 is blocked by 01, not passed
        self.assertEqual(w, ["W1 started while ticket 01 is not yet passed"])
        self.assertTrue(last("claim"))
        self.assertEqual(self.state("02")["owner"], "dev-a")
        self.assertEqual(self.events()[-1]["warn"], w)  # saved in the event (D4)
        _, w = self.rec("02", "claim", by="dev-b")
        self.assertEqual(w[-1], "W2 already owned by dev-a")
        self.assertTrue(last("claim"))
        _, w = self.rec("03", "handin", by="dev-c", sha="aaaaaaa")
        self.assertEqual(w, ["W3 handed in without a claim; owner taken from sender"])
        self.assertEqual(self.state("03")["owner"], "dev-c")
        w = squadtask.from_message(self.home, {"from": "qaw", "type": "PASS", "task": "03", "text": "PASS 03: sha 1234567 ok"},
                                   role="qa-whitebox")  # W5 through the hook path: a sha never handed in
        self.assertEqual(w, ["W5 PASS on a sha that is not the current hand-in: expected aaaaaaa, got 1234567; not counted"])
        self.assertEqual(self.state("03")["verdicts"], {})  # the stray PASS does not count for aaaaaaa
        n = len(self.events())
        _, w = self.rec("03", "pass", by="mgr", role="dev", slot=None)  # W4: other role, nothing written
        self.assertEqual(w, ["W4 not a checker; not counted"])
        self.assertEqual(len(self.events()), n)
        _, w = self.rec("04", "pass", by="qaw", slot="qaw")  # W5: no hand-in yet
        self.assertEqual(w, ["W5 PASS on sha (none named) but no hand-in is recorded"])
        _, w = self.rec("03", "pass", by="qaw", slot="qaw", sha="zzzzzzz")
        self.assertEqual(w, ["W5 PASS on a sha that is not the current hand-in: expected aaaaaaa, got zzzzzzz; not counted"])
        _, w = self.rec("03", "pass", by="mgr", slot="override")  # W6: manual override, QAs missing
        self.assertEqual(w, ["W6 passed by hand; 0 of 2 QAs PASS"])  # both QA PASSes named stray shas
        self.assertEqual(squadtask.word(self.state("03"), squadtask.checkers(self.home)), "passed")
        self.rec("03", "handin", by="dev-c", sha="bbbbbbb")
        _, w = self.rec("03", "merged", by="mgr", sha="cccccc1")  # W7
        self.assertEqual(w, ["W7 merged before it passed"])
        self.assertTrue(last("merged"))
        self.ticket(5, "Blocked by: none", status="Status: wontfix")
        _, w = self.rec("05", "claim", by="dev")
        self.assertEqual(w, ["W8 ticket is wontfix"])
        self.assertTrue(last("claim"))

    def test_blocker_passed_or_merged_is_not_open(self):
        self.passes("01")
        self.assertEqual(self.rec("02", "claim", by="dev")[1], [])
        self.ticket(3, "Blocked by: 04")
        self.rec("04", "claim", by="dev")
        self.rec("04", "merged", by="mgr", sha="cccccc1")
        self.assertEqual(self.rec("03", "claim", by="dev2")[1], [])  # merged, so not open (W7 is for 04 only)


class StoreAndHook(Base):
    def test_event_shape_and_fold_parity_with_ledger(self):  # T3, T4, T5 on the real samples
        order = [H_COMMIT, P_IDLE, H_RANGE, dict(P_SHA, **{"from": "qaw"}), dict(F_SHA, task="03", **{"from": "qab"}),
                 dict(H_RANGE, text="HANDIN 03: evidence sha 148a5f9 for the Tech Lead"),
                 {"from": "dev", "to": "tl", "type": "ASK", "task": "03", "text": "ASK 03: q"},
                 {"from": "dev", "to": "tl", "type": "BLOCKED", "task": "03", "text": "BLOCKED 03: waits"}]
        roles = {"qaw": "qa-whitebox", "qab": "qa-blackbox", "plugin-qab-cleanup": "qa-blackbox"}
        for r in order:
            squadtask.from_message(self.home, dict(r, ts="2026-11-07T00:00:00.000Z"), role=roles.get(r["from"], "dev"))
        evs = self.events()
        for e in evs:  # T4
            self.assertTrue({"v", "ts", "task", "ev", "by", "scope"} <= set(e))
            self.assertTrue(e["ev"] != "handin" or e["sha"])
        self.assertEqual([e["ev"] for e in evs], ["handin", "pass", "handin", "pass", "fail", "blocked"])  # ASK, evidence: none
        self.assertEqual(evs[0]["warn"], ["W3 handed in without a claim; owner taken from sender"])
        self.assertEqual(evs[0]["branch"], "squad/plugin/watchdog/plugin-dev-watchdog-2")
        st = self.state("03")
        led = squadledger.build(order)[0]
        self.assertEqual(st["verdicts"], led["verdicts"] or {})
        self.assertEqual(st["returns"], led["returns"])
        self.assertEqual(st["blocked_open"], led["blocked"] or [])
        self.assertEqual(st["sha"], led["sha"])

    def test_hook_entry_warns_and_never_fails(self):  # T1
        env = {k: v for k, v in os.environ.items() if not k.startswith(("SQUAD_", "SCOPE_DIR", "GOAL_DIR"))}
        env.update(SQUAD_ROLE="dev", SQUAD_NAME="dev")  # a Developer sending PASS: W4
        p = subprocess.run([sys.executable, str(CLI), "from-message", "--scope-home", str(self.home)],
                           input=json.dumps(dict(P_IDLE, **{"from": "dev"})), text=True, capture_output=True, env=env, timeout=20)
        self.assertEqual(p.returncode, 0)
        self.assertIn("W4 not a checker", json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"])
        p = subprocess.run([sys.executable, str(CLI), "from-message", "--scope-home", str(self.home)],
                           input="not json", text=True, capture_output=True, env=env, timeout=20)
        self.assertEqual((p.returncode, p.stdout), (0, ""))
        shutil.rmtree(self.sd / "task-events", ignore_errors=True)
        (self.sd / "task-events").write_text("a file, not a folder", encoding="utf-8")  # the store cannot be written
        self.assertEqual(self.rec("01", "claim", by="dev"), (None, []))  # logged, never raised

    def test_sender_role_comes_from_the_roster_not_the_running_pane(self):  # QA blackbox findings 1, 2
        env = {"SQUAD_ROLE": "qa-blackbox", "SQUAD_NAME": "qab"}  # a manual run in another agent's pane
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            msg = lambda frm, typ: {"from": frm, "type": typ, "task": "01", "text": typ + " 01"}  # noqa: E731
            squadtask.from_message(self.home, dict(msg("dev", "HANDIN"), text="HANDIN 01: commit aaaaaaa"))
            self.assertEqual(squadtask.from_message(self.home, msg("stranger", "PASS")), ["W4 not a checker; not counted"])
            squadtask.from_message(self.home, msg("qaw", "PASS"))
            self.assertEqual(squadtask.word(self.state(), squadtask.checkers(self.home)), "checking, 1 of 2 PASS")
            squadtask.from_message(self.home, msg("qab", "PASS"))
            self.assertEqual(squadtask.word(self.state(), squadtask.checkers(self.home)), "passed")  # both QAs, no Manager
            self.assertEqual({e["by"]: e["role"] for e in self.events()}["qaw"], "qa-whitebox")
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_blocked_by_leading_numbers_and_done_scope(self):  # T21, T22
        for line, ids in (("Blocked by: 02, 03", ["02", "03"]), ("Blocked by: #2 and 3", ["2", "3"]),
                          ("Blocked by: 02 (needs 3 tests)", ["02"]), ("Blocked by: none", [])):
            self.assertEqual(squadtask.parse_blocked_by(line), ids)
        sq = Path("/x/sq")
        self.assertEqual([squadtask.squad_dir_of(sq / d) for d in ("scopes/_done/a", "scopes/a", "goals/g")], [sq, sq, sq])

    def test_pass_from_non_qa_is_w4_and_fail_from_anyone_counts(self):  # T20, AC5, R7
        self.rec("01", "handin", by="dev", sha="aaaaaaa")
        for who, role in (("mgr", "manager"), ("tl", "team-lead"), ("tech", "tech-lead")):
            n = len(self.events())
            w = squadtask.from_message(self.home, {"from": who, "type": "PASS", "task": "01", "text": "PASS 01"}, role=role)
            self.assertEqual((w, len(self.events())), (["W4 not a checker; not counted"], n))
        squadtask.from_message(self.home, {"from": "tech", "type": "FAIL", "task": "01", "text": "FAIL 01"}, role="tech-lead")
        self.assertEqual(self.state()["verdicts"], {"tech": "FAIL"})
        self.assertEqual(squadtask.word(self.state(), squadtask.checkers(self.home)), "returned")
        # with a QA on the roster squad-evidence is never started (T20)
        orig, squadtask.evidence_check = squadtask.evidence_check, lambda *a: self.fail("evidence check started")
        try:
            squadtask.from_message(self.home, H_COMMIT | {"task": "01"}, role="dev")
        finally:
            squadtask.evidence_check = orig

    def test_cli_claim_exit_codes(self):  # T1: warning exits 0, usage error 2
        def run(*a):
            return subprocess.run([sys.executable, str(CLI), *a, "--scope-home", str(self.home)], text=True,
                                  capture_output=True, timeout=20)
        p = run("claim", "02", "--owner", "dev")
        self.assertEqual(p.returncode, 0)
        self.assertIn("warning: W1", p.stdout)
        self.assertEqual(run("claim", "02").returncode, 2)
        p = run("claim", "abc", "--owner", "dev")  # a bad ticket number is a usage error (AC15)
        self.assertEqual(p.returncode, 2)
        self.assertIn("ticket number", p.stderr)
        self.assertEqual(run("merged", "09").returncode, 2)
        self.assertEqual(run("show", "02", "--json").returncode, 0)

    def test_integration_and_promotion_are_tasks_and_rule_ids_are_not(self):  # ticket 12 AC1, AC3
        def run(*a):
            return subprocess.run([sys.executable, str(CLI), *a, "--scope-home", str(self.home)], text=True,
                                  capture_output=True, timeout=20)
        self.assertEqual(run("claim", "integration", "--owner", "dev").returncode, 0)
        self.assertEqual(run("handin", "promotion", "--sha", "abc1234", "--force").returncode, 0)
        self.assertEqual(run("handin", "integration", "--sha", "abc1234", "--force").returncode, 0)
        for bad in ("SQ-10", "12x", "Integration"):
            self.assertEqual(run("claim", bad, "--owner", "dev").returncode, 2, bad)
        rows = {r["task"]: r for r in json.loads(run("show", "--json").stdout)}
        self.assertEqual(sorted(rows), ["integration", "promotion"])
        self.assertEqual(rows["integration"]["state"]["owner"], "dev")
        before = self.events()
        squadtask.from_message(self.home, {"from": "dev", "type": "HANDIN", "task": "SQ-10",
                                           "text": "HANDIN SQ-10: branch b, commit abc1234"}, role="dev")
        self.assertEqual(self.events(), before)  # a rule id writes no event

    def test_concurrent_writers_and_mkdir_lock(self):  # T2
        code = ("import sys; sys.path.insert(0, %r); import squadtask\n"
                "for i in range(25): squadtask.record(%r, '01', 'blocked', by='w'+sys.argv[1], why='x'*5000)\n"
                % (str(BIN), str(self.home)))
        ps = [subprocess.Popen([sys.executable, "-c", code, str(i)]) for i in range(2)]
        for p in ps:
            self.assertEqual(p.wait(timeout=60), 0)
        self.assertEqual(len(self.events()), 50)  # every line intact (readers skip bad lines)
        raw = squadtask.store_path(self.sd, "s1").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(raw), 50)
        saved, squadtask.fcntl = squadtask.fcntl, None
        try:
            self.rec("01", "claim", by="dev")
        finally:
            squadtask.fcntl = saved
        self.assertEqual(self.events()[-1]["ev"], "claim")
        self.assertFalse(os.path.exists(str(squadtask.store_path(self.sd, "s1")) + ".lock.d"))


class NoQaEvidence(Base):
    """D9, T19, T24, AC4, AC20: no QA on the roster; the evidence is the scope's own folder `tasks/<ticket>/` (no git)."""
    SHA = "a" * 10

    def setUp(self):
        super().setUp()
        rows = "| Agent | Role | Scope | Owns | Status | Session |\n| --- | --- | --- | --- | --- | --- |\n"
        (self.home / "roster.md").write_text(rows + "| dev | dev | s1 |  | live | f |\n", encoding="utf-8")
        self.folder = self.home / "tasks" / "ticket-01-x"   # the ticket file's path minus .md
        (self.folder / "img").mkdir(parents=True)

    def commit(self, body, image=True):
        """Writes the evidence (it is not committed any more); returns the sha the HANDIN names."""
        if image:
            (self.folder / "img" / "a.png").write_bytes(b"png")
        (self.folder / "evidence.md").write_text(body, encoding="utf-8")
        return self.SHA

    def handin(self, sha, **kw):
        txt = "HANDIN 01: branch squad/sq/s1/dev, commit %s" % sha
        return squadtask.from_message(self.home, {"from": "dev", "type": "HANDIN", "task": "01", "text": txt}, role="dev")

    def word(self):
        return squadtask.word(self.state(), squadtask.checkers(self.home))

    def test_valid_evidence_passes_with_no_message(self):  # AC4
        w = self.handin(self.commit("## Behaviour\n![a](img/a.png)\n"))
        self.assertEqual(w, ["W3 handed in without a claim; owner taken from sender"])
        e = self.events()
        self.assertEqual([x["ev"] for x in e], ["handin", "pass"])
        self.assertEqual((e[1]["slot"], e[1]["by"], e[1]["role"], e[1]["sha"]), ("evidence", "hook", "hook", e[0]["sha"]))
        self.assertEqual(self.word(), "passed")

    def test_hook_records_evidence_pass_for_a_no_qa_team_with_retired_qa_rows(self):  # 15 AC2
        hdr = "| Agent | Role | Scope | Owns | Status | Session |\n| --- | --- | --- | --- | --- | --- |\n"
        (self.home / "roster.md").write_text(hdr + "| qaw | qa-whitebox | s1 | x | retired | c |\n"
                                             "| qab | qa-blackbox | s1 | x | retired | d |\n"
                                             "| dev | dev | s1 |  | live | f |\n", encoding="utf-8")
        (self.home / "scope.md").write_text("team: tech-lead, designer\n", encoding="utf-8")
        self.handin(self.commit("## Behaviour\n![a](img/a.png)\n"))
        e = self.events()
        self.assertEqual([(x["ev"], x.get("slot"), x.get("by")) for x in e], [("handin", None, "dev"), ("pass", "evidence", "hook")])
        self.assertEqual(self.word(), "passed")

    def test_missing_image_is_w9_on_event_and_output_no_pass(self):  # AC4, R9
        w = self.handin(self.commit("![a](img/gone.png)\n", image=False))
        self.assertTrue(any(x.startswith("W9 evidence check failed: ") and "gone.png" in x for x in w))
        e = self.events()
        self.assertEqual([x["ev"] for x in e], ["handin"])
        self.assertTrue(any(x.startswith("W9") for x in e[0]["warn"]))
        self.assertEqual(self.word(), "in progress")  # never `checking, 0 of 0`
        self.assertIn("W9", squadtask.hook_output(w))

    def test_gate_refuses_a_handin_whose_evidence_check_fails(self):  # EVID-0: the 13 evidence-only returns
        bad = self.commit("![a](img/gone.png)\n", image=False)
        why = squadtask.handin_gate(self.home, "HANDIN 01: branch squad/sq/s1/dev, commit %s" % bad)
        self.assertIn("refused [EVID-0]", why)
        self.assertIn("gone.png", why)
        good = self.commit("![a](img/a.png)\n")
        self.assertIsNone(squadtask.handin_gate(self.home, "HANDIN 01: branch squad/sq/s1/dev, commit %s" % good))

    def test_gate_lets_a_check_that_could_not_run_through(self):  # never wedge a Developer on tooling
        shutil.rmtree(self.home / "tasks")   # no ticket file: the check cannot run
        self.assertIsNone(squadtask.handin_gate(self.home, "HANDIN 01: branch squad/sq/s1/dev, commit %s" % self.SHA))

    def test_gate_hook_denies_the_send_message(self):
        bad = self.commit("![a](img/gone.png)\n", image=False)
        payload = {"tool_name": "SendMessage", "tool_input": {"to": "qaw", "message": "HANDIN 01: branch squad/sq/s1/dev, commit %s" % bad}}
        code = "import runpy,sys; sys.argv=['g']; runpy.run_path(%r, run_name='__main__')" % str(BIN / "squad-handin-gate")
        r = subprocess.run([sys.executable, "-c", code], input=json.dumps(payload), capture_output=True, text=True,
                           env=dict(os.environ, SCOPE_DIR=str(self.home), PYTHONPATH=str(BIN)))
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "deny"))

    def test_override_and_tip_moves_check_again(self):  # W6, AC20 (the board derives `sha changed`; the next HANDIN re-checks)
        self.handin(self.commit("![a](img/gone.png)\n", image=False))
        _, w = self.rec("01", "pass", by="mgr", slot="override")
        self.assertEqual(w, ["W6 passed by hand; evidence check not ok"])
        self.assertEqual(self.word(), "passed")
        self.handin(self.commit("![a](img/a.png)\n"))
        self.assertEqual(self.events()[-1]["slot"], "evidence")


class Commands(unittest.TestCase):
    """ADR 0050: handin, pass and fail check, record and name the recipients; the message then only notifies."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "proj"
        self.sd = self.root / ".claude" / "squads" / "sq"
        self.home = self.sd / "scopes" / "s1"
        (self.home / "tasks" / "01").mkdir(parents=True)
        (self.home / "scope.md").write_text("team: team-lead, qa-white, qa-black\n", encoding="utf-8")
        (self.home / "roster.md").write_text(ROSTER, encoding="utf-8")
        (self.home / "tasks" / "01.md").write_text("# 01\n\nStatus: ready-for-agent\n", encoding="utf-8")
        (self.home / "tasks" / "01" / "evidence.md").write_text("## Behaviour\nok\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        self.wt = self.root / ".worktrees" / "sq" / "s1" / "dev"
        self.git("worktree", "add", "-q", str(self.wt), "-b", "squad/sq/s1/dev")
        self.sha = self.commit()

    def git(self, *a, cwd=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=str(cwd or self.root), check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self):
        self.git("commit", "-q", "--allow-empty", "-m", "work", cwd=self.wt)
        return self.git("rev-parse", "--short=10", "HEAD", cwd=self.wt)

    def run_(self, who, role, *a, cwd=None):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("SQUAD_", "SCOPE_", "GOAL_", "GIT_"))}
        return subprocess.run([sys.executable, str(CLI), *a], cwd=str(cwd or self.root), text=True, capture_output=True, timeout=30,
                              env={**e, "SQUAD_NAME": who, "SQUAD_ROLE": role, "SCOPE_DIR": str(self.home)})

    def state(self):
        return squadtask.fold(squadtask.read_events(self.sd, "s1")).get("1")

    def events(self):
        return [e["ev"] for e in squadtask.read_events(self.sd, "s1")]

    def message(self, who, typ, text):
        return squadtask.from_message(self.home, {"from": who, "type": typ, "task": "01", "text": text})

    def test_handin_records_the_commit_and_names_the_checkers_and_its_message_adds_nothing(self):
        r = self.run_("dev", "dev", "handin", "01", "--sha", "HEAD", cwd=self.wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("to: qaw, qab\n", r.stdout)
        text = r.stdout.splitlines()[-1]
        self.assertTrue(text.startswith("HANDIN 01: branch squad/sq/s1/dev, commit %s." % self.sha), text)
        self.assertEqual((self.state()["sha"], self.state()["branch"]), (self.sha, "squad/sq/s1/dev"))
        n = self.events()
        self.assertEqual(self.message("dev", "HANDIN", text), [])
        self.assertEqual(self.events(), n)
        self.assertIsNone(squadtask.handin_gate(self.home, text))

    def test_a_commit_that_does_not_exist_is_refused_and_a_worktree_commit_is_found_from_the_root(self):
        r = self.run_("dev", "dev", "handin", "01", "--sha", "abc1234")
        self.assertEqual((r.returncode, self.events()), (1, []))
        self.assertIn("no commit abc1234", r.stderr)
        self.assertEqual(self.run_("tl", "team-lead", "handin", "01", "--sha", self.sha).returncode, 0)

    def test_a_commit_already_on_main_warns(self):  # a document task recorded against whatever HEAD was
        r = self.run_("tl", "team-lead", "handin", "01", "--sha", "HEAD")
        self.assertIn("warning: W10", r.stdout)

    def test_a_task_with_no_commit_is_handed_in_by_its_files(self):
        doc = self.home / "tasks" / "01" / "proposal.md"
        doc.write_text("one\n", encoding="utf-8")
        r = self.run_("dev", "dev", "handin", "01", "--files")
        self.assertEqual(r.returncode, 0, r.stderr)
        sha = self.state()["sha"]
        self.assertEqual(squadledger.parse_handin(r.stdout.splitlines()[-1])["sha"], sha)
        (self.home / "tasks" / "01" / "evidence.md").write_text("## Behaviour\nok\n## Review\nfine\n", encoding="utf-8")
        self.assertEqual(self.run_("qaw", "qa-whitebox", "pass", "01", "--sha", sha).returncode, 0)  # the review text is no change
        doc.write_text("two\n", encoding="utf-8")
        r = self.run_("qab", "qa-blackbox", "pass", "01", "--sha", sha)
        self.assertEqual(r.returncode, 1)
        self.assertIn("files changed", r.stderr)

    def test_the_manager_closes_a_passed_task_with_no_commit(self):
        self.run_("dev", "dev", "handin", "01", "--files")
        sha = self.state()["sha"]
        for who, role in (("qaw", "qa-whitebox"), ("qab", "qa-blackbox")):
            self.run_(who, role, "pass", "01", "--sha", sha)
        chk = squadtask.checkers(self.home)
        self.assertEqual(squadtask.next_step(self.state(), chk), ("passed, no commit to merge: run `squad-task merged 01`", "manager"))
        r = self.run_("mgr", "manager", "merged", "01")
        self.assertEqual((r.returncode, r.stdout), (0, "recorded merged 01\n"), r.stderr)
        self.assertEqual((self.state()["merged_sha"], squadtask.next_step(self.state(), chk)), (sha, None))
        self.run_("dev", "dev", "handin", "01", "--sha", self.sha)  # a commit hand-in later: a merge is expected again
        self.assertFalse(self.state()["files"])

    def test_verdicts_need_the_handed_in_sha_and_the_checker_itself(self):
        self.assertEqual(self.run_("qaw", "qa-whitebox", "pass", "01", "--sha", self.sha).returncode, 1)  # nothing handed in
        self.run_("dev", "dev", "handin", "01", "--sha", self.sha)
        new = self.commit()
        n = self.events()
        for who, role, args in (("qaw", "qa-whitebox", ["--sha", new]), ("dev", "dev", ["--sha", self.sha, "--slot", "qaw"]),
                                ("tl", "team-lead", ["--sha", self.sha, "--slot", "qaw"])):
            self.assertEqual(self.run_(who, role, "pass", "01", *args).returncode, 1, args)
        self.assertEqual(self.run_("qaw", "qa-whitebox", "pass", "01").returncode, 2)  # no --sha
        self.assertEqual(self.events(), n)
        r = self.run_("qaw", "qa-whitebox", "fail", "01", "--sha", self.sha, "--why", "AC2: wrong total")
        self.assertIn("to: dev, tl\nFAIL 01: sha %s. AC2: wrong total" % self.sha, r.stdout)
        self.assertEqual(self.message("qaw", "FAIL", r.stdout.splitlines()[-1]), [])
        self.assertEqual(self.state()["returns"], 1)

    def test_a_message_without_the_command_is_still_recorded(self):
        self.message("dev", "HANDIN", "HANDIN 01: branch squad/sq/s1/dev, commit %s" % self.sha)
        self.message("qaw", "PASS", "PASS 01: sha %s" % self.sha)
        self.assertEqual(self.state()["verdicts"], {"qaw": "PASS"})
        self.run_("qaw", "qa-whitebox", "fail", "01", "--sha", self.sha)
        self.message("qaw", "PASS", "PASS 01: sha %s, my FAIL was wrong" % self.sha)  # a new verdict, not the recorded one
        self.assertEqual(self.state()["verdicts"], {"qaw": "PASS"})

    def test_gate_refuses_a_handin_message_that_names_no_commit(self):
        why = squadtask.handin_gate(self.home, "HANDIN 01: tasks/01/proposal.md is ready. No branch or commit.")
        self.assertIn("squad-task handin 01 --sha HEAD", why)
        self.assertIn("--files", why)

    def test_a_pair_passes_only_on_its_reviewer(self):  # SIZE-26: the hand-in never fills the slot by itself
        (self.home / "scope.md").write_text("team: none\nmode: pair\n", encoding="utf-8")
        (self.home / "roster.md").write_text("\n".join(ROSTER.splitlines()[:3]) + "\n", encoding="utf-8")
        r = self.run_("mgr", "manager", "handin", "01", "--sha", self.sha, "--branch", "squad/sq/s1/dev")
        self.assertEqual((r.returncode, self.events()), (0, ["handin"]))
        self.assertNotIn("SendMessage", r.stdout)
        self.run_("mgr", "manager", "pass", "01", "--sha", self.sha, "--slot", "evidence")
        self.assertTrue(squadtask.is_passed(self.state(), squadtask.checkers(self.home)))


if __name__ == "__main__":
    unittest.main()
