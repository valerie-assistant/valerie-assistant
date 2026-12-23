import os
import tempfile
import unittest
from unittest import mock

import skills

FIVE = ["offline-research-assistant", "personal-coordinator", "computer-health",
        "specialist-coordinator", "remote-approval-manager"]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AI_SKILLS_VALERIE = os.path.expanduser("~/Documents/Projects/ai-skills/valerie")


class SkillDiscoveryTest(unittest.TestCase):
    def test_all_five_names_are_discovered_from_a_folder(self):
        d = tempfile.mkdtemp()
        for n in FIVE:
            with open(os.path.join(d, n + ".md"), "w", encoding="utf-8") as f:
                f.write(f"name: {n}\ndescription: test {n}\n---\nDo the thing.\n")
        found = {}
        skills._load_folder(d, found)
        self.assertEqual(sorted(found), sorted(FIVE))

    def test_user_copy_overrides_builtin_same_name(self):
        b, u = tempfile.mkdtemp(), tempfile.mkdtemp()
        open(os.path.join(b, "computer-health.md"), "w").write("name: computer-health\n---\nbuilt-in\n")
        open(os.path.join(u, "computer-health.md"), "w").write("name: computer-health\n---\nuser\n")
        with mock.patch.object(skills, "BUILTIN_DIR", b), mock.patch.object(skills.cfg_mod, "SKILLS_DIR", u):
            self.assertEqual(skills.load_skills()["computer-health"]["prompt"], "user")

    def test_bundled_builtin_folder_has_no_key_material(self):
        bad = ("BEGIN PRIVATE", "api_key=", "apikey=", "password=", "token=", "sk-")
        for fn in os.listdir(skills.BUILTIN_DIR):
            text = open(os.path.join(skills.BUILTIN_DIR, fn), encoding="utf-8").read().lower()
            for b in bad:
                self.assertNotIn(b.lower(), text, f"{fn} contains {b!r}")

    @unittest.skipUnless(os.path.isdir(AI_SKILLS_VALERIE), "ai-skills checkout not present")
    def test_reviewed_ai_skills_folder_loads_without_error(self):
        found = {}
        skills._load_folder(AI_SKILLS_VALERIE, found)
        self.assertTrue(found)   # whatever is there parses; missing new files are reported by the next test
        missing = [n for n in FIVE if n not in found]
        if missing:
            print("\n[not yet in ai-skills/valerie: %s]" % ", ".join(missing))


if __name__ == "__main__":
    unittest.main()
