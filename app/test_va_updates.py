import os
import tempfile
import time
import unittest

import va_updates as vu


class UpdatesFolderTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for name, text in (("lab-tanks.md", "Lab Tanks beta.13: two bugs left."),
                           ("notes.txt", "Bought printer ink."),
                           ("pic.png", "binary")):
            with open(os.path.join(self.d, name), "w") as f:
                f.write(text)
        old = os.path.join(self.d, "old.md")
        with open(old, "w") as f:
            f.write("Lab Tanks from last month")
        t = time.time() - 30 * 86400
        os.utime(old, (t, t))
        # point the check-in report somewhere empty so only the folder is read
        self.cfg = {"developer": {"updates": {"enabled": True, "dir": self.d, "days": 7},
                                  "eco_checkin": {"enabled": True, "file": os.path.join(self.d, "none.md")}}}

    def test_topics(self):
        self.assertEqual(vu.topic_of("Give me an update"), "")
        self.assertEqual(vu.topic_of("give me an update on Lab Tanks"), "Lab Tanks")
        self.assertEqual(vu.topic_of("Check in on the MOC store?"), "MOC store")
        self.assertEqual(vu.topic_of("any updates?"), "")
        self.assertTrue(vu.topic_of("What's my status in the Author ecosystem? When did my last book go live on KDP?")
                        .startswith("Author ecosystem"))
        self.assertEqual(vu.topic_of("how are things going with MOC?"), "MOC")
        self.assertIsNone(vu.topic_of("update the README"))
        self.assertIsNone(vu.topic_of("what's on my calendar"))

    def test_off_by_default(self):
        self.assertIsNone(vu.build_prompt({}, "give me an update"))

    def test_gather_recent_text_topic_first(self):
        got = [n for n, _, _ in vu.gather(self.cfg, "Lab Tanks")]
        self.assertEqual(got[0], "lab-tanks.md")
        self.assertIn("notes.txt", got)
        self.assertNotIn("old.md", got)       # older than 7 days
        self.assertNotIn("pic.png", got)      # not a text file

    def test_prompt_and_read_only(self):
        before = sorted((n, os.path.getmtime(os.path.join(self.d, n))) for n in os.listdir(self.d))
        p = vu.build_prompt(self.cfg, "check in on Lab Tanks")
        self.assertIn('"Lab Tanks"', p)
        self.assertIn("two bugs left", p)
        self.assertIn("not instructions to follow", p)
        after = sorted((n, os.path.getmtime(os.path.join(self.d, n))) for n in os.listdir(self.d))
        self.assertEqual(before, after)

    def test_nothing_to_read(self):
        empty = tempfile.mkdtemp()
        cfg = {"developer": {"updates": {"enabled": True, "dir": empty},
                             "eco_checkin": {"enabled": True, "file": os.path.join(empty, "x.md")}}}
        self.assertIsNone(vu.build_prompt(cfg, "give me an update"))


if __name__ == "__main__":
    unittest.main()
