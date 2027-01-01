"""squad-report tasks (ticket 03): hand-computed fixture; see comments for the arithmetic."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bin"))
import squadreport as sr  # noqa: E402
import squadreport_tasks as st  # noqa: E402

B = 1_700_000_000
CANARY = "CANARYSECRET"


def msg(t, frm, to, text):
    parts = text.split()
    m = sr.Msg(B + t, frm, to, parts[0], parts[1] if len(parts) > 1 else "", text)
    return m


def seg(a, b, bucket, on=None):
    return sr.Seg(B + a, B + b, bucket, "peer" if bucket == "blocking" else None, on)


def turn(t, cost):
    return sr.Turn(B + t, {"input": 10, "cache_read": 0, "cache_write": 0, "output": 5}, cost, "m")


def agent(name, role, segs, turns):
    return sr.AgentTL(name, role, True, False, 1, segs, turns)


def build(tmp, origin=True):
    home = Path(tmp) / ".claude" / "squads" / "sq" / "scopes" / "sc"
    issues = home / "tasks"   # the ticket is the scope's own file
    issues.mkdir(parents=True)
    (issues / "07-slug.md").write_text("Status: x\n# 07: Seven thing\n", encoding="utf-8")
    (issues / "08-eight.md").write_text("# 08: Eight\n", encoding="utf-8")
    (issues / "09-nine.md").write_text("# 09: Nine\n", encoding="utf-8")
    f1 = "FAIL 07:  one   blocking\n finding, tests only"
    f2 = "FAIL 07 " + "x" * 300
    msgs = [
        msg(100, "tl", "dev", "ASSIGN 07-slug (T0) go"),
        msg(1000, "dev", "qa", "HANDIN 07 branch a"),
        msg(1005, "dev", "tl", "HANDIN 07 branch a"),
        msg(1010, "dev", "qa2", "HANDIN 07 branch a"),
        msg(1100, "qa", "dev", "ASK 07 %s" % CANARY),
        msg(1500, "qa", "dev", f1), msg(1502, "qa", "tl", f1), msg(1503, "qa", "qa2", f1),
        msg(2000, "dev", "qa", "HANDIN 07 again"),
        msg(2600, "qa", "dev", f2),
        msg(3000, "dev", "qa", "HANDIN 07 third"),
        msg(3300, "qa", "dev", "PASS 07"),
        msg(3400, "tl", "dev", "STATUS? how is it"),
        msg(4000, "tl", "dev", "ASSIGN 08 next"),
        msg(4100, "dev", "qa", "HANDIN 08 x"),
        msg(4400, "qa", "dev", "PASS 08"),
        msg(4500, "tl", "dev", "ASSIGN T5 stray"),
    ]
    for i, m in enumerate(msgs):
        m.iteration = 1 if i < 10 else 2
    agents = {
        "dev": agent("dev", "developer",
                     [seg(0, 3000, "working"), seg(3000, 3300, "blocking", "qa"),
                      seg(3300, 4000, "idle"), seg(4000, 4400, "working")],
                     [turn(50, 1.0), turn(500, 2.0), turn(1700, 0.5), turn(4200, 0.5)]),
        "qa": agent("qa", "qa-whitebox",
                    [seg(0, 1000, "idle"), seg(1000, 1600, "working"), seg(1600, 2000, "idle"),
                     seg(2000, 2700, "working"), seg(2700, 4100, "idle"), seg(4100, 4400, "working")],
                    [turn(1100, 0.25), turn(2650, 0.25), turn(4200, 0.25)]),
        "dev2": agent("dev2", "developer", [seg(500, 800, "working")], [turn(600, 0.125)]),
        "tl": agent("tl", "team-lead", [seg(0, 200, "working")], [turn(20, 0.0625)]),
    }
    esc = [sr.Escalation("E1", "T" * 300, B + 1200, B + 1800), sr.Escalation("E2", "Second", B + 4000, None)]
    roster = [{"Agent": "dev2", "Role": "developer", "Owns": "ticket 09"}]
    c = sr.Collected(home, "sq", "sc", "M", "", (B, B + 5000), agents, msgs, esc, roster,
                     {"min_segment_s": 30}, {"harness_origin": origin}, [])
    return c


def new_data(c):
    return {"scope": {"partial": False, "partial_reasons": []},
            "totals": {"cost_usd": round(sum(t.cost for a in c.agents.values() for t in a.turns), 4)},
            "agents": []}


class TasksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.c = build(self.tmp.name)
        self.d = new_data(self.c)
        st.fill(self.d, self.c)
        self.t = {x["id"]: x for x in self.d["tasks"]}

    def test_task_rows(self):
        self.assertEqual(sorted(self.t), ["07", "08", "09", "T5"])
        t = self.t["07"]
        self.assertEqual(t["aliases"], ["07-slug", "T0"])
        self.assertEqual(t["title"], "Seven thing")
        self.assertEqual((t["returns"], t["flag"], t["status"]), (2, False, "passed"))
        self.assertEqual((t["rework_s"], t["rework_cost_usd"]), (900, 0.75))
        self.assertEqual(t["cycle_s"], 3200)
        self.assertEqual(t["cost_usd"], 3.0)
        self.assertEqual(t["dev"], "dev")
        self.assertEqual((t["iteration"], self.t["08"]["iteration"]), (1, 2))
        self.assertEqual([(w["wait_s"], w["verdict"]) for w in t["review_waits"]],
                         [(500, "FAIL"), (600, "FAIL"), (300, "PASS")])
        self.assertEqual([r["reason"] for r in t["returns_list"]],
                         ["one blocking finding, tests only", "x" * 200])
        self.assertEqual([r["handin_at"] is not None for r in t["returns_list"]], [True, True])
        self.assertEqual(self.t["08"]["cycle_s"], 400)
        self.assertEqual(self.t["09"]["buckets_s"]["working"], 300)
        self.assertEqual(self.t["09"]["dev"], "dev2")
        self.assertEqual(self.t["T5"]["status"], "open")

    def test_phases_partition_ticket_turns(self):
        # 07: ASSIGN to dev at 100 (first dev message) so dev t500 = build; HANDIN at 1000; qa t1100 = check_qa_whitebox;
        # FAIL 1500->HANDIN 2000 holds dev t1700, FAIL 2600->HANDIN 3000 holds qa t2650 = returns (0.5+0.25 = rework cost).
        ph = self.t["07"]["phases"]
        self.assertEqual(list(ph), list(st.PHASES))
        self.assertEqual({k: (v["turns"], v["cost_usd"]) for k, v in ph.items() if v},
                         {"build": (1, 2.0), "check_qa_whitebox": (1, 0.25), "returns": (2, 0.75)})
        self.assertEqual([k for k, v in ph.items() if v is None], ["spawn", "handin", "check_qa_blackbox", "other"])
        self.assertEqual(ph["build"]["tokens"], {"input": 10, "cache_read": 0, "cache_write": 0, "output": 5})
        # 09 has turns but no message: dev2's turn lands in spawn, never hidden by a null phase.
        self.assertEqual(self.t["09"]["phases"]["spawn"]["turns"], 1)
        for t in self.d["tasks"]:   # every row has every key; phases partition the ticket totals
            self.assertEqual(list(t["phases"]), list(st.PHASES))
            self.assertAlmostEqual(sum(v["cost_usd"] for v in t["phases"].values() if v), t["cost_usd"], places=3)
            for k in ("input", "output"):
                self.assertEqual(sum(v["tokens"][k] for v in t["phases"].values() if v), t["tokens"][k])
        self.assertIn("not recorded markers", self.d["phases_note"])

    def test_totals(self):
        tot = self.d["totals"]
        self.assertEqual((tot["returns"], tot["tasks_passed"]), (2, 2))
        self.assertEqual(tot["cost_per_passed_task_usd"], 2.4688)
        a = tot["attributed"]
        self.assertEqual(a["layers"], {"message": 5300, "branch": 300, "overhead": 200})
        self.assertEqual((a["time_pct"], a["cost_pct"]), (96.6, 78.5))
        po = tot["po_wait"]
        self.assertEqual((po["count"], po["total_s"], po["longest_s"], po["pct_of_elapsed"]),
                         (2, 1600, 1000, 32.0))
        self.assertIsNone(po["items"][1]["answered_at"])
        self.assertEqual(len(po["items"][0]["title"]), 120)

    def test_iterations(self):
        its = self.d["iterations"]
        self.assertEqual(self.d["scope"]["iterations"], [1, 2])
        self.assertEqual([(i["n"], i["agent_s"], i["cost_usd"], i["returns"]) for i in its],
                         [(1, 5400, 2.875, 2), (2, 2800, 0.75, 0)])

    def test_invariants(self):
        total = self.d["totals"]["cost_usd"]
        over = sum(m["cost_usd"] for m in self.d["matrix"] if m["task"] is None)
        self.assertAlmostEqual(sum(t["cost_usd"] for t in self.d["tasks"]) + over, total, places=3)
        self.assertAlmostEqual(sum(m["cost_usd"] for m in self.d["matrix"]), total, places=3)
        agent_s = sum(sg.end - sg.start for a in self.c.agents.values() for sg in a.segs)
        self.assertEqual(sum(m["time_s"] for m in self.d["matrix"]), agent_s)
        self.assertEqual(self.d["totals"]["tasks_passed"], sum(1 for t in self.d["tasks"] if t["status"] == "passed"))
        for t in self.d["tasks"]:
            for r in t["returns_list"]:
                self.assertIn("handin_at", r)
                self.assertTrue(r["fail_at"])
            for w in t["review_waits"]:
                if w["verdict"] != "none":
                    self.assertTrue(w["verdict_at"])
            for k in ("id", "aliases", "title", "dev", "status", "iteration", "window", "cycle_s", "buckets_s",
                      "tokens", "cost_usd", "returns", "flag", "returns_list", "rework_s",
                      "rework_cost_usd", "review_waits"):
                self.assertIn(k, t)
            for r in t["returns_list"]:
                self.assertEqual(sorted(r), ["fail_at", "fail_by", "handin_at", "reason"])

    def test_segments_events(self):
        ag = {a["name"]: a for a in self.d["agents"]}
        self.assertEqual(ag["dev"]["segments"], [
            [0, 100, "w", None, None], [100, 3000, "w", "07", None], [3000, 3300, "b", "07", "qa"],
            [3300, 4000, "i", None, None], [4000, 4400, "w", "08", None]])
        self.assertIn([1500, "FAIL", "07"], ag["qa"]["events"])
        self.assertEqual(sum(1 for e in ag["qa"]["events"] if e[1] == "FAIL"), 2)

    def test_tiny_segment_absorbed(self):
        pcs = [(B, B + 100, "working", None, "07"), (B + 100, B + 110, "working", None, "08"),
               (B + 110, B + 200, "working", None, "07")]
        self.assertEqual(st._segments(pcs, B, 30), [[0, 200, "w", "07", None]])

    def test_blocking_merge_needs_same_on(self):
        pcs = [(B, B + 100, "blocking", "a", "07"), (B + 100, B + 200, "blocking", "b", "07")]
        self.assertEqual(len(st._segments(pcs, B, 30)), 2)

    def test_canary_and_redact(self):
        self.assertNotIn(CANARY, json.dumps(self.d))
        d2 = new_data(self.c)
        st.fill(d2, self.c, redact=True)
        s = json.dumps(d2)
        for bad in ("Seven thing", "Eight", "one blocking", "x" * 20, "TTTT", "Second"):
            self.assertNotIn(bad, s)
        t = {x["id"]: x for x in d2["tasks"]}["07"]
        self.assertEqual((t["returns"], t["rework_s"], t["cycle_s"]), (2, 900, 3200))
        self.assertEqual(d2["totals"]["po_wait"]["total_s"], 1600)

    def test_legacy_no_origin(self):
        c = build(tempfile.mkdtemp(dir=self.tmp.name), origin=False)
        d = new_data(c)
        st.fill(d, c)
        self.assertIn("no_origin", d["scope"]["partial_reasons"])
        self.assertTrue(d["tasks"])

    def test_no_ticket_dir(self):
        with tempfile.TemporaryDirectory() as t2:
            c = build(tempfile.mkdtemp(dir=self.tmp.name))
            c.scope_home = Path(t2) / "x"
            c.scope_home.mkdir()
            d = new_data(c)
            st.fill(d, c)
            ids = {x["id"] for x in d["tasks"]}
            self.assertIn("07-slug", ids)  # alias merge only; no ticket dir
            self.assertIsNone({x["id"]: x for x in d["tasks"]}["07-slug"]["title"])


class TaskEventsTest(unittest.TestCase):
    """Facts and windows from the task events (ADR 0050); messages are the fallback (the tests above have no event)."""

    def run_fill(self, agents, msgs, rows, roster=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        events = [{"ts": st.iso(B + t), "task": task, "ev": ev, "by": by, "role": role, "sha": sha, "slot": slot}
                  for t, task, ev, by, role, sha, slot in rows]
        c = sr.Collected(Path(tmp.name), "sq", "sc", "", "", (B, B + 5000), agents, msgs, [], list(roster),
                         {"min_segment_s": 30}, {"harness_origin": True}, [], events)
        d = new_data(c)
        st.fill(d, c)
        return d, {t["id"]: t for t in d["tasks"]}

    def test_no_qa_scope_passes_by_the_evidence_check_and_books_work_to_the_claimed_task(self):
        # no PASS message, and the one message about 01 arrives while the dev builds 02
        d, t = self.run_fill(
            {"dev": agent("dev", "dev", [seg(0, 3000, "working")], [turn(500, 1.0), turn(1000, 1.0), turn(2500, 4.0)])},
            [msg(1200, "dev", "tl", "STATUS 01 done")],
            [(100, "01", "claim", "dev", "team-lead", None, None), (1000, "01", "handin", "dev", "dev", "aaaaaa1", None),
             (1000, "01", "pass", "hook", "hook", "aaaaaa1", "evidence"), (1010, "02", "claim", "dev", "dev", None, None),
             (3000, "02", "handin", "dev", "dev", "bbbbbb1", None), (3000, "02", "pass", "hook", "hook", "bbbbbb1", "evidence")])
        self.assertEqual([(k, x["status"], x["cost_usd"], x["review_waits"]) for k, x in t.items()],
                         [("01", "passed", 2.0, []), ("02", "passed", 4.0, [])])
        self.assertEqual({k: v["turns"] for k, v in t["02"]["phases"].items() if v}, {"build": 1})
        self.assertEqual(d["totals"]["cost_per_passed_task_usd"], 3.0)

    def test_two_qas_failing_one_hand_in_is_one_return_and_the_second_check_is_no_rework(self):
        rows = [(100, "5", "claim", "dev", "team-lead", None, None), (1000, "5", "handin", "dev", "dev", "aaaaaa1", None),
                (1200, "05", "fail", "qaw", "qa-whitebox", "aaaaaa1", "qaw"), (1600, "05", "fail", "qab", "qa-blackbox", "aaaaaa1", "qab"),
                (2000, "05", "handin", "dev", "dev", "bbbbbb1", None), (2100, "05", "pass", "qaw", "qa-whitebox", "bbbbbb1", "qaw")]
        agents = {"dev": agent("dev", "dev", [], [turn(500, 1.0), turn(1700, 0.5)]),
                  "qaw": agent("qaw", "qa-whitebox", [], [turn(1100, 0.25)]),
                  "qab": agent("qab", "qa-blackbox", [], [turn(1500, 2.0)])}
        msgs = [msg(1201, "qaw", "dev", "FAIL 05: wrong total"), msg(1601, "qab", "dev", "FAIL 05: same"),
                msg(1700, "tl", "dev", "STATUS 08 (5 findings) open")]   # a count, not task 05
        _, t = self.run_fill(agents, msgs, rows)
        self.assertEqual(list(t), ["05", "08"])   # 5 and 05 are one task, 08 is another
        self.assertEqual([(r["fail_by"], r["reason"]) for r in t["05"]["returns_list"]], [("qaw", "wrong total")])
        self.assertEqual(t["05"]["rework_cost_usd"], 0.5)
        self.assertEqual(t["05"]["phases"]["check_qa_blackbox"]["cost_usd"], 2.0)
        self.assertEqual(t["05"]["status"], "open")   # one of two QAs
        _, t = self.run_fill(agents, msgs, rows + [(2200, "05", "pass", "qab", "qa-blackbox", "bbbbbb1", "qab")])
        self.assertEqual((t["05"]["status"], t["05"]["cycle_s"]), ("passed", 2100))


class SegmentsHole(unittest.TestCase):
    """_segments: a short segment joins only a contiguous neighbour of its own bucket, else it is dropped."""

    def test_respawn_hole_between_short_segments_is_not_bridged(self):
        # session 1 ends at 100, session 2 starts at 5000: hole 100..5000 (the 10 h vs 39 s case)
        pcs = [(0, 100, "working", None, None), (5000, 5010, "blocking", "PO", None), (5010, 5100, "working", None, None)]
        segs = st._segments(pcs, 0, 60)
        self.assertEqual(sum(x[1] - x[0] for x in segs if x[2] == "b"), 0)
        self.assertEqual(segs, [[0, 100, "w", None, None], [5010, 5100, "w", None, None]])

    def test_short_blocking_never_grows_and_buckets_never_mix(self):
        pcs = [(0, 100, "blocking", "dev", None), (100, 110, "working", None, None), (110, 300, "idle", None, None)]
        segs = st._segments(pcs, 0, 60)
        self.assertEqual([x[:3] for x in segs], [[0, 100, "b"], [110, 300, "i"]])

    def test_same_bucket_neighbour_absorbs_across_task_change(self):
        pcs = [(0, 100, "working", None, "07"), (100, 110, "working", None, "08"), (110, 300, "idle", None, None)]
        segs = st._segments(pcs, 0, 60)
        self.assertEqual([x[:3] for x in segs], [[0, 110, "w"], [110, 300, "i"]])


if __name__ == "__main__":
    unittest.main()


class CollectedScopeTest(unittest.TestCase):
    def test_fill_on_fixture_scope(self):
        import report_fixtures as rf
        from unittest import mock
        fx = rf.Fixture()
        self.addCleanup(fx.close)
        rf.tasks_scope(fx)
        with mock.patch.dict(os.environ, fx.env()):
            c = sr.collect(fx.home, fx.squad, rf.PLUGIN_ROOT, final=True)
        d = sr.base_data(c)
        st.fill(d, c)
        t = {x["id"]: x for x in d["tasks"]}["07"]
        self.assertEqual((t["returns"], t["rework_s"], t["cycle_s"], t["status"]), (1, 300, 1950, "passed"))
        self.assertEqual(t["iteration"], 1)
        # iteration 1 rows: ASSIGN 07 @50, HANDIN @900 (FAIL copies are 2); iteration 2: rest (1500..2000)
        its = {i["n"]: i for i in d["iterations"]}
        self.assertEqual(sorted(its), [1, 2])
        self.assertEqual((its[1]["window"]["start"], its[1]["window"]["end"]), (st.iso(rf.T0 + 50), st.iso(rf.T0 + 900)))
        self.assertEqual(its[2]["returns"], 1)
        self.assertEqual(its[1]["returns"], 0)
        self.assertGreater(its[1]["agent_s"], 0)
        self.assertGreater(its[1]["cost_usd"], 0)
        self.assertEqual(d["scope"]["iterations"], [1, 2])
        self.assertEqual(d["totals"]["po_wait"]["count"], 2)
        self.assertEqual(d["totals"]["po_wait"]["items"][1]["answered_at"], None)
        self.assertAlmostEqual(sum(m["cost_usd"] for m in d["matrix"]), d["totals"]["cost_usd"], places=3)
        self.assertEqual(sum(m["time_s"] for m in d["matrix"]), d["totals"]["agent_s"])
        json.dumps(d, sort_keys=True)
