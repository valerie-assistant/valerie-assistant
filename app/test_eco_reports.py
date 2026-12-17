import datetime as dt
import os
import tempfile
import unittest

import eco_reports as er

REPORT = """# Ecosystem check-in
As of Wednesday December 16, 2026 at 7:24 PM. Refreshed at 7 AM, noon and 5 PM; cleared at midnight.
Work done after the last refresh will not show here until the next one.

## Author
### Email
SKIPPED: wrong account connected; nothing was read.

### Worker files updated in the last 24 hours
- 19:20 Documents/a/seen.json
- 17:54 Documents/a/report.md

## MOC
### Email
Inbox: x@example.com. Last 24 hours.
8 received, 7 unread, 2 starred or important.

## Starred or important
- 2026-12-16 16:03 UTC | Ted at Foundable <ted@x.com> | Task update: directory [starred/important]
  preview
- 2026-12-16 14:47 UTC | "Roberta Franco" <r@y.co> | circling back [starred/important]

## Everything else
- 2026-12-16 14:56 UTC | Composio <n@z.dev> | Scheduled migration

### Worker files updated in the last 24 hours
- 17:54 Documents/m/report.md

## Cairn
### Email
SKIPPED: no expected Gmail address is set for this ecosystem yet.

### Worker files updated in the last 24 hours
- none
"""
TODAY = dt.date(2026, 12, 16)


class EcoCheckinTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.f = os.path.join(self.d, "ECOSYSTEM-CHECKIN.md")
        with open(self.f, "w") as fh:
            fh.write(REPORT)
        self.cfg = {"developer": {"eco_checkin": {"enabled": True, "file": self.f}}}

    def test_off_by_default(self):
        self.assertEqual(er.status({}, TODAY), ("off", None))

    def test_parse_sections_despite_inner_headings(self):
        r = er.load(self.cfg, TODAY)
        self.assertEqual([e["label"] for e in r["ecos"]], ["Author", "MOC", "Cairn"])
        moc = r["ecos"][1]
        self.assertEqual((moc["email"]["received"], moc["email"]["unread"]), (8, 7))
        self.assertEqual(moc["email"]["important"], [("Ted at Foundable", "Task update: directory"),
                                                     ("Roberta Franco", "circling back")])
        self.assertEqual(len(moc["files"]), 1)
        self.assertEqual(r["ecos"][2]["files"], [])
        self.assertTrue(r["ecos"][0]["email"]["skipped"])

    def test_spoken_has_as_of_and_keeps_ecosystems_apart(self):
        said = er.spoken(er.load(self.cfg, TODAY), sep="\n").splitlines()
        self.assertIn("as of 7:24 PM", said[0])
        self.assertTrue(said[1].startswith("Author: email was skipped") and "2 worker files" in said[1])
        self.assertTrue(said[2].startswith("MOC: 8 emails came in, 7 unread") and "Ted at Foundable" in said[2])
        self.assertTrue(said[3].startswith("Cairn:") and "no worker files" in said[3])

    def test_old_or_missing_report_is_none(self):
        self.assertEqual(er.status(self.cfg, dt.date(2026, 12, 17))[0], "none")
        os.remove(self.f)
        self.assertEqual(er.status(self.cfg, TODAY)[0], "none")

    def test_read_only(self):
        before = os.path.getmtime(self.f)
        er.load(self.cfg, TODAY)
        self.assertEqual(os.path.getmtime(self.f), before)
        self.assertEqual(os.listdir(self.d), ["ECOSYSTEM-CHECKIN.md"])

    def test_intents(self):
        self.assertTrue(er.is_mail_check("check my email"))
        self.assertFalse(er.is_mail_check("reply to the email from Ted"))
        self.assertTrue(er.is_checkin("Do my check-in: new email, anything waiting"))
        self.assertFalse(er.is_checkin("what's on my calendar today?"))


if __name__ == "__main__":
    unittest.main()
