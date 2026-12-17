import os
import tempfile
import time
import unittest

import eco_reports as er

MOC = """# MOC email report, 2026-12-16

Inbox: someone@example.com. Last 24 hours.
8 received, 7 unread, 2 starred or important.

## Starred or important
- 2026-12-16 16:03 UTC | Ted at Foundable <ted@x.com> | Task update: directory [starred/important]
  preview text
- 2026-12-16 14:47 UTC | "Roberta Franco" <r@y.co> | circling back [starred/important]

## Everything else
- 2026-12-16 14:56 UTC | Composio <n@z.dev> | Scheduled migration
"""


class EcoReportsTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for eco, text in (("moc", MOC), ("author", "# Author\n\nSKIPPED: wrong account connected.\n")):
            os.makedirs(os.path.join(self.d, eco))
            with open(os.path.join(self.d, eco, "EMAIL-latest.md"), "w") as f:
                f.write(text)
        self.cfg = {"developer": {"eco_email_reports": {"enabled": True, "dir": self.d}}}

    def test_off_by_default(self):
        self.assertFalse(er.enabled({}))
        self.assertEqual(er.load({}), [])
        self.assertEqual(er.load({"developer": {"eco_email_reports": {"enabled": False, "dir": self.d}}}), [])

    def test_parse_counts_and_important(self):
        r = er.parse(MOC)
        self.assertEqual((r["received"], r["unread"]), (8, 7))
        self.assertEqual(r["important"], [("Ted at Foundable", "Task update: directory"), ("Roberta Franco", "circling back")])
        self.assertEqual(r["others"], 1)

    def test_load_skips_missing_and_keeps_separate(self):
        reps = er.load(self.cfg)
        self.assertEqual([r["eco"] for r in reps], ["author", "moc"])  # cairn has no file
        said = er.spoken(reps)
        self.assertIn("Author: the email report was skipped", said)
        self.assertIn("MOC: 8 emails came in, 7 unread", said)
        self.assertIn("Ted at Foundable, Task update: directory", said)
        # one ecosystem per sentence: the Author sentence names nothing from MOC
        author_part = said.split("MOC:")[0]
        self.assertNotIn("Ted", author_part)

    def test_stale_age_mentioned(self):
        p = os.path.join(self.d, "moc", "EMAIL-latest.md")
        old = time.time() - 20 * 3600
        os.utime(p, (old, old))
        said = er.spoken(er.load(self.cfg))
        self.assertIn("this report is 20 hours old", said)
        self.assertIn("MOC email (this report is 20 hours old)", er.screen_text(er.load(self.cfg)))

    def test_intents(self):
        self.assertTrue(er.is_mail_check("check my email"))
        self.assertFalse(er.is_mail_check("reply to the email from Ted"))
        self.assertTrue(er.is_checkin("Do my check-in: new email, anything waiting"))
        self.assertFalse(er.is_checkin("what's on my calendar today?"))


if __name__ == "__main__":
    unittest.main()
