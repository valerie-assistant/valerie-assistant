import os
import tempfile
import unittest

import config as cfg_mod
import skills


class BuiltinSkillsTest(unittest.TestCase):
    def setUp(self):
        self.saved = cfg_mod.SKILLS_DIR
        self.user_dir = tempfile.mkdtemp()
        cfg_mod.SKILLS_DIR = self.user_dir

    def tearDown(self):
        cfg_mod.SKILLS_DIR = self.saved

    def test_builtin_valerie_skills_load_with_empty_user_folder(self):
        loaded = skills.load_skills()
        self.assertIn("journalist-interviewer", loaded)
        self.assertIn("setup-guide", loaded)
        self.assertTrue(loaded["setup-guide"]["description"])

    def test_user_skill_with_same_name_overrides_builtin(self):
        path = os.path.join(self.user_dir, "setup-guide.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("name: setup-guide\ndescription: My own setup\n---\nMy body\n")
        loaded = skills.load_skills()
        self.assertEqual(loaded["setup-guide"]["description"], "My own setup")

    def test_lan_skills_are_built_in(self):
        loaded = skills.load_skills()
        for name in ("lan-scope", "lan-device-inventory", "lan-device-control", "lan-computer-help"):
            self.assertIn(name, loaded)

    def test_missing_user_folder_does_not_crash(self):
        cfg_mod.SKILLS_DIR = os.path.join(self.user_dir, "does-not-exist")
        loaded = skills.load_skills()
        self.assertIn("journalist-interviewer", loaded)


if __name__ == "__main__":
    unittest.main()
