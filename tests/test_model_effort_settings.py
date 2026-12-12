"""T9: model and effort live in templates/squad/settings/<role>.json, not in agents/*.md."""
import json
import re
import unittest

from squadtest import ROOT
BASE = "c1be501"  # permissions are compared with this commit
ROLES = ["architect", "ba", "designer", "dev", "manager", "qa-blackbox", "qa-whitebox", "team-lead", "tech-lead", "process-coach"]
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


def frontmatter(path):
    lines = path.read_text().splitlines()
    end = lines.index("---", 1)
    return lines[1:end]


class ModelEffortSettingsTest(unittest.TestCase):
    def test_no_role_file_frontmatter_carries_model_or_effort(self):
        for role in ROLES:
            with self.subTest(role=role):
                fm = frontmatter(ROOT / "agents" / f"{role}.md")
                self.assertEqual([l for l in fm if re.match(r"(model|effort):", l)], [])
                self.assertTrue(any(l.startswith("name:") for l in fm))

    def test_every_settings_file_has_both_keys_with_allowed_values(self):
        for role in ROLES:
            with self.subTest(role=role):
                d = json.loads((ROOT / "templates/squad/settings" / f"{role}.json").read_text())
                self.assertRegex(d["model"], r"^[A-Za-z0-9][][A-Za-z0-9._-]*$")
                self.assertIn(d["effortLevel"], EFFORTS)

    def test_manager_and_team_lead_defaults(self):
        want = {"manager": ("opus", "medium"), "team-lead": ("sonnet", "low"), "architect": ("opus", "high")}
        for role, pair in want.items():
            with self.subTest(role=role):
                d = json.loads((ROOT / "templates/squad/settings" / f"{role}.json").read_text())
                self.assertEqual((d["model"], d["effortLevel"]), pair)


if __name__ == "__main__":
    unittest.main()
