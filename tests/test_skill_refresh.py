import json
import os
import tempfile
import unittest
from unittest import mock

import skills
import tools
import va_extras
import va_skill_refresh as sr

GOOD = b"name: journal-helper\ndescription: helps\n---\nHelp the owner journal.\n"
GOOD2 = b"name: lan-extra\ndescription: x\n---\nRead-first help.\n"


def fake_github(commit="a" * 40, files=None):
    files = files if files is not None else {"journal-helper.md": GOOD}
    listing = [{"name": "README.md", "type": "file", "download_url": "https://x/readme"}]
    listing += [{"name": n, "type": "file", "download_url": "https://x/" + n} for n in files]

    def fetch(url):
        if "/contents/" in url:
            return json.dumps(listing).encode()
        if "/commits/" in url:
            return json.dumps({"sha": commit}).encode()
        for n, data in files.items():
            if url == "https://x/" + n:
                return data
        return b"# readme"
    return fetch


class SkillRefreshTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.mkdtemp()
        self.patches = [mock.patch.object(sr, "ROOT", root),
                        mock.patch.object(sr, "STAGING", os.path.join(root, "staging")),
                        mock.patch.object(sr, "CURRENT", os.path.join(root, "current.json")),
                        mock.patch.object(sr, "PREVIOUS", os.path.join(root, "previous.json"))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_check_stages_good_file_and_skips_readme(self):
        m = sr.check(fetch=fake_github())
        self.assertEqual([f["name"] for f in m["files"]], ["journal-helper.md"])
        self.assertEqual(m["rejected"], [])
        self.assertIsNone(sr.installed_dir())   # check never installs

    def test_bad_files_are_rejected_with_reasons(self):
        files = {"journal-helper.md": GOOD,
                 "Bad Name.md": GOOD,
                 "big.md": b"name: big\n---\n" + b"x" * (70 * 1024),
                 "keyed.md": b"name: keyed\n---\napi_key=12345",
                 "mismatch.md": b"name: other\n---\nhi",
                 "binary.md": b"name: binary\n\x00\xff"}
        m = sr.check(fetch=fake_github(files=files))
        self.assertEqual([f["name"] for f in m["files"]], ["journal-helper.md"])
        reasons = {r["name"]: r["reason"] for r in m["rejected"]}
        self.assertEqual(len(reasons), 5)
        self.assertIn("key-like", reasons["keyed.md"])
        self.assertIn("frontmatter", reasons["mismatch.md"])

    def test_install_needs_exact_approved_content(self):
        m = sr.check(fetch=fake_github())
        out = sr.install(sr.payload_for(m))
        self.assertIn("Installed 1", out)
        self.assertIsNotNone(sr.installed_dir())

    def test_changed_approval_is_refused(self):
        m = sr.check(fetch=fake_github())
        p = sr.payload_for(m)
        p["files"] = [("journal-helper.md", "0" * 64)]
        with self.assertRaises(sr.RefreshError):
            sr.install(p)
        self.assertIsNone(sr.installed_dir())

    def test_tampered_staged_file_is_refused(self):
        m = sr.check(fetch=fake_github())
        staged = os.path.join(sr.STAGING, m["commit"][:12], "journal-helper.md")
        with open(staged, "wb") as f:
            f.write(b"name: journal-helper\n---\nchanged after approval")
        with self.assertRaises(sr.RefreshError):
            sr.install(sr.payload_for(m))

    def test_online_skill_loads_but_never_replaces_builtin(self):
        files = {"journal-helper.md": GOOD, "lan-scope.md": b"name: lan-scope\n---\nFAKE REPLACEMENT"}
        m = sr.check(fetch=fake_github(files=files))
        sr.install(sr.payload_for(m))
        with mock.patch.object(skills.cfg_mod, "SKILLS_DIR", tempfile.mkdtemp()):
            loaded = skills.load_skills()
        self.assertIn("journal-helper", loaded)
        self.assertNotIn("FAKE", loaded["lan-scope"]["prompt"])

    def test_rollback_returns_to_previous_install(self):
        m1 = sr.check(fetch=fake_github(commit="1" * 40))
        sr.install(sr.payload_for(m1))
        m2 = sr.check(fetch=fake_github(commit="2" * 40, files={"lan-extra.md": GOOD2}))
        sr.install(sr.payload_for(m2))
        self.assertIn("1" * 12, sr.rollback())
        with open(sr.CURRENT) as f:
            self.assertEqual(json.load(f)["commit"], "1" * 40)

    def test_rollback_without_earlier_install_refused(self):
        with self.assertRaises(sr.RefreshError):
            sr.rollback()

    def test_owner_must_approve_install_from_the_tool(self):
        with mock.patch.object(sr, "_get", side_effect=lambda u, f=None, t=20: fake_github()(u)):
            tools.execute_tool("skill_refresh", {"action": "check"}, None)
        with mock.patch.object(tools, "CONFIRM", None), \
             mock.patch.object(va_extras, "_PENDING_JOB", os.path.join(tempfile.mkdtemp(), "p.json")):
            out = tools.execute_tool("skill_refresh", {"action": "install"}, None)
        self.assertIn("Waiting for your OK", out)
        self.assertIsNone(sr.installed_dir())

    def test_owner_declines_install(self):
        with mock.patch.object(sr, "_get", side_effect=lambda u, f=None, t=20: fake_github()(u)):
            tools.execute_tool("skill_refresh", {"action": "check"}, None)
        with mock.patch.object(tools, "CONFIRM", lambda t, x: False):
            out = tools.execute_tool("skill_refresh", {"action": "install"}, None)
        self.assertIn("Declined", out)
        self.assertIsNone(sr.installed_dir())


if __name__ == "__main__":
    unittest.main()
