"""Rule wording and citations: sentences a composed role must carry, `[ID]` pointers that resolve, card lines.
One home for the small per-ticket files it replaces (advisor, designer, manager M/L, manager inbox, process citations)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rulesview import ROOT, composed, run

MANAGER = composed("manager", "M")


def rule(rid):
    return MANAGER.split(f"## {rid} ")[1].split(" ## ")[0]


class CitationsTest(unittest.TestCase):
    def test_lint_resolves_every_pointer(self):
        r = run("lint", "--plugin-root", str(ROOT))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, ""), r.stdout)

    def test_an_unknown_pointer_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "plugin"
            shutil.copytree(ROOT / "templates/squad/process", root / "templates/squad/process")
            f = root / "templates/squad/process/core.md"
            f.write_text(f.read_text().replace("[WHO-1e]", "[MSG-99]"))
            r = run("lint", "--plugin-root", str(root))
        self.assertEqual(r.returncode, 1)
        self.assertIn("unknown pointer [MSG-99]", r.stdout)

    def test_third_return_notice_cites_a_real_rule(self):
        src = (ROOT / "bin" / "squad-log-message").read_text(encoding="utf-8")
        self.assertIn("spawn one subagent (model opus, effort high) before the next HANDIN and note it in the task file [LC-25]", src)
        r = run("rule", "LC-25")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("## LC-25 "))
        for needle in ("3 returns", "marked complex", "ONE subagent", "`model: opus`", "`effort: high`", "this rule asks, as the Agent tool requires"):
            self.assertIn(needle, r.stdout)
        self.assertIn("The Tech Lead, else the Manager, marks a complex task", run("rule", "LC-26").stdout)

    def test_advisor_is_off_for_every_role_and_an_overlay_still_wins(self):
        # "" turns it off; null makes Claude Code refuse the whole settings file (probed 2026-10-22).
        def effective(tmp, role):
            return subprocess.run([sys.executable, str(ROOT / "bin" / "squadsettings.py"), "effective", "--role", role,
                                   "--squad-dir", tmp, "--template-root", str(ROOT)], capture_output=True, encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / "settings"
            sd.mkdir()
            for role in ("dev", "tech-lead"):
                (sd / (role + ".local.json")).write_text("{}", encoding="utf-8")
            self.assertEqual(json.loads(effective(tmp, "dev").stdout)["advisorModel"], "")
            self.assertEqual(json.loads(effective(tmp, "tech-lead").stdout)["advisorModel"], "")
            (sd / "dev.local.json").write_text(json.dumps({"advisorModel": "opus"}), encoding="utf-8")
            (sd / "tech-lead.local.json").write_text(json.dumps({"advisorModel": ""}), encoding="utf-8")
            self.assertEqual(json.loads(effective(tmp, "dev").stdout)["advisorModel"], "opus")
            self.assertEqual(json.loads(effective(tmp, "tech-lead").stdout)["advisorModel"], "")
        for f in (ROOT / "templates/squad/settings").glob("*.json"):
            self.assertEqual(json.loads(f.read_text(encoding="utf-8"))["advisorModel"], "", f.name)


class ManagerWordingTest(unittest.TestCase):
    def test_s_keeps_developer_spawning_and_routing(self):
        ms = composed("manager", "S")
        self.assertNotIn("## SPAWN-5a", ms)  # the Team Lead spawns Developers
        self.assertNotIn("## MSG-18", ms)
        mm = composed("manager", "L")  # Team Lead exists at L only
        self.assertNotIn("## SPAWN-5a", mm)
        self.assertNotIn("## MSG-18", mm)

    def test_three_returns_go_to_the_team_lead_at_every_team_shape(self):
        """The Team Lead steps in ([LC-7b]); the Manager only hears of it ([MSG-6]); no Manager variant."""
        from test_dev_rules_size import compose
        for size in "SML":
            text = compose("manager", size).decode()
            self.assertEqual(set(re.findall(r"(?m)^## (LC-7[a-z]?) ", text)), {"LC-7b"}, size)

    def test_retained_duties(self):
        for token in ("Adding a role", "Merge only on the PO's request", "squad-inbox add", "Process Coach", "squad-close <squad> --scope"):
            self.assertIn(token, composed("manager", "L", goal="yes"))


class DesignerAndTaskIdWordingTest(unittest.TestCase):
    def test_consuming_roles_mention_the_design_folder(self):
        for role in ("dev", "qa-blackbox", "tech-lead"):
            self.assertIn("ui-design/", composed(role, "M", design="yes"), role)

    def test_tech_lead_keys_on_design_yes(self):
        self.assertIn("## LC-11 Design with a UI", composed("tech-lead", "L", design="yes"))
        self.assertNotIn("## LC-11 ", composed("tech-lead", "L", design="no"))

    def test_task_id_rule_text_reaches_dev_qa_and_team_lead(self):
        for role in ("dev", "qa-whitebox", "team-lead"):
            self.assertIn("the ticket number `NN` alone, never an alias or slug", composed(role, "M"))


class CardRoutesTest(unittest.TestCase):
    COMMON = ["started by the squad Manager", "the Manager's briefing", "message from the Manager"]
    ALLOW = {  # a card line that says "Manager" must carry one of these
        "team-lead.md": COMMON + ["the Manager hears from you only"], "process-coach.md": COMMON + ["the Manager decides"],
        "tech-lead.md": COMMON + ["go to the Manager"], "manager.md": [""],  # the Manager's own card
    }

    def test_every_manager_line_of_a_card_is_allowed(self):
        for p in sorted((ROOT / "agents").glob("*.md")):
            allowed = self.ALLOW.get(p.name, self.COMMON + ["unless the Manager settles a dispute"])
            for n, line in enumerate(p.read_text().splitlines(), 1):
                if "Manager" in line:
                    with self.subTest(file=p.name, line=n):
                        self.assertTrue(any(a in line for a in allowed), f"{p.name}:{n}: {line}")


class ManagerInboxWordingTest(unittest.TestCase):
    BULLET, CARRIES, CHECKIN = rule("ITER-4"), rule("ITER-5"), rule("ITER-11")  # the inbox lines moved from the card to these rules

    def test_a_note_with_nothing_to_decide_goes_through_kind_read(self):
        self.assertIn("A note with nothing to decide", self.BULLET)
        self.assertIn("goes through `squad-inbox add --kind read`", self.BULLET)

    def test_a_resolved_question_is_withdrawn(self):
        self.assertIn('`squad-inbox withdraw E<n> --reason "<why>"`), not left open', self.BULLET)

    def test_existing_rules_of_the_bullet_stay(self):
        for s in ("One `squad-inbox add` per Bash call, never two.", '`--blocks ""`', "no pipe and no unquoted heredoc"):
            self.assertIn(s, self.BULLET)

    def test_checkin_is_one_inbox_item(self):
        for s in ("squad-inbox add", "--kind read", "--kind answer"):
            self.assertIn(s, self.CHECKIN)

    def test_checkin_keeps_its_contents_and_cleanup(self):
        for s in ("evidence links", "3 returns", "open escalations", "proposed role-instruction changes",
                  "delete its row from `escalations.md`"):
            self.assertIn(s, self.CHECKIN)

    def test_carries_only_existing_sentences_stay(self):
        for s in ("Never offer a merge, push or deploy as an item", "that stays the PO's explicit request in this chat"):
            self.assertIn(s, self.CARRIES)


class WordingATest(unittest.TestCase):
    """Task 01 (fable-advisor): done means merged; attached rules; one session per run; no dead clause."""

    PROC = ROOT / "templates/squad/process"

    def text(self, name):
        return (self.PROC / name).read_text()

    def test_passed_is_not_called_done(self):
        for name, old in (("lifecycle.md", "never enough for done"), ("sizes.md", "counts as done"), ("starting.md", "Done rule"), ("starting.md", "Done means"),
                          ("starting.md", "dependencies are done"), ("teams.md", "new Done"), ("spawning.md", "task is done"),
                          ("goal.md", "scope is done"), ("cost.md", "after every DONE"), ("iterations.md", "what is done")):
            with self.subTest(old=old):
                self.assertNotIn(old, self.text(name))

    def test_live_run_and_design_shots_roles_are_not_empty(self):
        for name, rid in (("review.md", "REV-5a"), ("evidence.md", "EVID-5")):
            self.assertIn(f"## {rid} ", self.text(name))
            self.assertRegex(self.text(name), rf"## {rid} [^\n]*\nroles: dev\n")

    def test_developer_session_may_run_a_queue(self):
        self.assertIn("queued run of tasks in one area", self.text("starting.md"))

    def test_no_dead_suggest_clause(self):
        for f in self.PROC.glob("*.md"):
            self.assertNotIn("never suggest it to the PO", f.read_text())


class WordingBTest(unittest.TestCase):
    """Task 02 (fable-advisor): one verdict rule, shots as a starting point, PO decides, when-keys, citations."""

    PROC = ROOT / "templates/squad/process"

    def head(self, name, rid):
        t = (self.PROC / name).read_text()
        return t.split(f"## {rid} ")[1].split("\n## ")[0]

    def test_manager_confirmation_is_not_a_pass(self):
        self.assertNotIn("your `PASS`", self.head("evidence.md", "EVID-3a"))

    def test_blackbox_never_signs_off_from_shots_alone(self):
        self.assertIn("never sign off from shots alone", self.head("review.md", "REV-9"))
        self.assertIn("starting point", self.head("sizes.md", "SIZE-17d"))
        self.assertNotIn("does not count", self.head("sizes.md", "SIZE-17d"))

    def test_the_po_decides_irreversible_choices(self):
        self.assertNotIn("decides every time", self.head("sizes.md", "SIZE-22"))
        self.assertIn("[ITER-2]", self.head("sizes.md", "SIZE-22"))

    def test_when_keys(self):
        self.assertNotIn("qa-black", self.head("iterations.md", "ITER-3").split("\n\n")[0])
        self.assertIn("diff check", self.head("review.md", "REV-14a"))

    def test_citations_and_small_items(self):
        for name, rid in (("iterations.md", "ITER-2"), ("iterations.md", "ITER-17"), ("core.md", "CORE-3")):
            self.assertNotIn("[WHO-1b]", self.head(name, rid))
        self.assertNotIn("[WHO-2b]", self.head("goal.md", "GOAL-6b"))
        self.assertNotIn("[PROMO-2]", self.head("sizes.md", "SIZE-24b"))
        self.assertIn("`DECISION 13, 14:", self.head("messages.md", "MSG-9"))
        for f in self.PROC.glob("*.md"):
            self.assertNotIn("Chieu", f.read_text(), f.name)


class TaskStageWordsTest(unittest.TestCase):
    """Ticket 05 (task-claim-gates): process text uses passed/merged, no confirmer, gates warn."""

    def test_no_stage_called_done_and_no_confirmer_pass(self):
        core = composed("dev", "M").split("## CORE-1 ")[1].split(" ## ")[0]
        self.assertIn("checking → passed", core)
        self.assertNotIn("→ done", core)
        rev = (ROOT / "templates/squad/process/review.md").read_text()
        self.assertIn("Send no `PASS`", rev)
        self.assertIn("never `PASS`", rev)
        lc = rule("LC-27")
        for s in ("only `merged` is done", "Gates warn, never block", "squad-task", "`squad-evidence check`"):
            self.assertIn(s, lc)
        self.assertIn("squad-task merged NN", run("rule", "MRG-4").stdout)  # a phase rule: printed at merge time


class SmallRulesTest(unittest.TestCase):
    def test_bundle_long_wait_and_experiment_rules(self):
        self.assertIn("one `HANDIN` lists each ticket", rule("LC-6c").replace("One `HANDIN`", "one `HANDIN`"))
        self.assertIn("1h cache lifetime", rule("COST-8b"))
        self.assertIn("squad-respawn --lazy", rule("COST-8b"))
        self.assertIn("CACHE_TTL_S", rule("COST-8b"))
        self.assertIn("next quiet point", rule("COST-8b"))  # task 19 AC3
        self.assertNotIn("at any context length", rule("COST-8b"))
        c15 = rule("COST-15")  # warmcache 04 AC3
        for s_ in ("55 min", "50k", "roles/<you>.notes.md", "lazily", "COST-13b"):
            self.assertIn(s_, c15)

    def test_cost_3_carries_the_cost_hook_and_cost_1_and_9_are_gone(self):  # task 19 AC1, AC2, AC4
        text = composed("qa-whitebox")
        cost3 = text.split("## COST-3 ")[1].split(" ## ")[0]
        for s in ("never a percent", "Stop-hook", "compaction", "squad-respawn"):
            self.assertIn(s, cost3)
        self.assertNotIn("new task", cost3)
        self.assertNotIn("## COST-1 ", text)
        self.assertNotIn("## COST-9 ", text)
        removed = (ROOT / "templates/squad/process/_removed.md").read_text(encoding="utf-8")
        for rid in ("COST-1", "COST-9"):
            self.assertRegex(removed, rf"## {rid} \(removed in v13\)\nwhy: .+\nreplaced_by: COST-3")
        proc = ROOT / "templates/squad/process/iterations.md"
        t = proc.read_text().split("## ITER-18 ")[1]
        self.assertIn("metric and baseline", t)
        self.assertIn("remove the rule", t)


class RoutineGatesTest(unittest.TestCase):
    def test_iter19_and_old_wording(self):
        pd = ROOT / "templates/squad/process"
        t = (pd / "iterations.md").read_text(encoding="utf-8").split("## ITER-19 ")[1]
        for s in ("Close a passed scope", "Start the next scope", "Full `--tz` suite",
                  "Merge, push, deploy", "The team, at the start or changed", "A scope outside the agreed plan",
                  "non-blocking", "[info] <scope> closed; say undo", "[info] <scope> team: <roles>; say undo", "`--blocks \"\"`", "--kind read"):
            self.assertIn(s, t)
        self.assertIn("nothing here changes ([ITER-17])", t)
        self.assertNotIn("Team, plan or scope change", t)  # ADR 0046: team and plan go ahead with a notice
        self.assertNotIn("The PO confirms the close at a check-in",
                         (pd / "closing.md").read_text(encoding="utf-8"))
        self.assertIn("non-blocking", (ROOT / "CLAUDE.md").read_text(encoding="utf-8"))


class CheckTableRulesTest(unittest.TestCase):
    def test_rules_reach_the_right_roles(self):
        dev = composed("dev", team=("qa-white",))
        self.assertIn("checks --template", dev)
        qab = ("qa-black",)  # tech-ac = dev, a QA blackbox: the Developer assembles, the Manager accepts
        self.assertIn("## EVID-9c ", composed("dev", team=qab))
        self.assertIn("## EVID-9e ", composed("manager", team=qab))
        for team in ((), ("qa-white", "qa-black")):
            self.assertNotIn("## EVID-9c ", composed("dev", team=team))
            self.assertNotIn("## EVID-9e ", composed("manager", team=team))
        self.assertIn("## EVID-9d ", composed("team-lead", team=()))
        self.assertNotIn("## EVID-9d ", composed("team-lead", team=("qa-white",)))
        for role, team in (("qa-whitebox", ("qa-white",)), ("qa-blackbox", qab)):
            self.assertIn("`squad-evidence checks", composed(role, team=team))


if __name__ == "__main__":
    unittest.main()
