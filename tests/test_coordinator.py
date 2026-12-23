import datetime as dt
import glob
import json
import os
import tempfile
import unittest

import va_coordinator as vc

REPORT_A = "=== Work ===\nEmail (imap): 2 unread\n  [id 101] * Ann: invoice\n  [id 102] * Bo: draft\nBoard: [row 7] Fix cover"
REPORT_A2 = REPORT_A + "\n  [id 103] * Cy: new"
REPORT_B = "=== Home ===\nEmail (imap): 1 unread\n  [id 900] * Dee: school"
T1 = dt.datetime(2026, 12, 23, 9, 0)
T2 = dt.datetime(2026, 12, 23, 12, 30)
T3 = dt.datetime(2026, 12, 23, 20, 0)


class CoordinatorTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "state.json")

    def rec(self, ws, text, now, complete=True):
        return vc.record(ws, text, vc.extract_items(text), now=now, path=self.path, complete=complete)

    def test_keys_are_stable_and_include_problems(self):
        items = vc.extract_items(REPORT_A + "\nEmail: unavailable - timeout")
        self.assertIn("email:101", items)
        self.assertIn("board:7", items)
        self.assertTrue(any(k.startswith("problem:") for k in items))
        self.assertEqual(vc.extract_items(REPORT_A), vc.extract_items(REPORT_A))

    def test_repeated_report_is_not_counted_twice(self):
        self.rec("work", REPORT_A, T1)
        again = self.rec("work", REPORT_A, T2)
        self.assertTrue(again["duplicate"])
        self.assertEqual(len(vc.open_items("work", self.path)), 3)

    def test_open_items_carry_forward_and_new_ones_are_added(self):
        self.rec("work", REPORT_A, T1)
        r = self.rec("work", REPORT_A2, T2)
        self.assertFalse(r["duplicate"])
        self.assertEqual(len(vc.open_items("work", self.path)), 4)

    def test_item_leaves_only_on_a_complete_report(self):
        self.rec("work", REPORT_A, T1)
        self.rec("work", "=== Work ===\n  [id 101] * Ann: invoice", T2, complete=False)
        self.assertEqual(len(vc.open_items("work", self.path)), 3)   # incomplete report clears nothing
        self.rec("work", "=== Work ===\n  [id 101] * Ann: invoice x", T3, complete=True)
        open_now = vc.open_items("work", self.path)
        self.assertTrue(any("invoice x" in t for t in open_now))
        self.assertFalse(any("Bo: draft" in t for t in open_now))   # 102 left a complete report: cleared

    def test_missed_check_ins_are_counted_once_after_restart(self):
        self.rec("work", REPORT_A, T1)
        # the laptop was off through 12:30 and 20:00; next completed check-in is the morning after
        r = self.rec("work", REPORT_A2, dt.datetime(2026, 12, 24, 9, 0))
        self.assertEqual(r["missed"], 2)
        self.assertEqual(vc.missed_slots(T1.isoformat(timespec="minutes"), dt.datetime(2026, 12, 24, 9, 0)), 2)

    def test_state_survives_restart(self):
        self.rec("work", REPORT_A, T1)
        self.assertEqual(vc.last_completed("work", self.path), T1.isoformat(timespec="minutes"))
        self.assertEqual(len(vc.open_items("work", self.path)), 3)

    def test_workspaces_stay_separate(self):
        self.rec("work", REPORT_A, T1)
        self.rec("home", REPORT_B, T1)
        self.assertEqual(len(vc.open_items("home", self.path)), 1)
        self.assertFalse(any("Ann" in t for t in vc.open_items("home", self.path)))
        self.assertFalse(any("Dee" in t for t in vc.open_items("work", self.path)))

    def test_corrupt_file_is_moved_aside_not_erased(self):
        open(self.path, "w").close(); open(self.path, "w").write("{not json")
        self.assertEqual(vc.open_items("work", self.path), [])
        self.assertTrue(glob.glob(self.path + ".corrupt-*"))

    def test_workspace_required(self):
        with self.assertRaises(vc.CoordinatorError):
            vc.record("", REPORT_A, {}, now=T1, path=self.path)


if __name__ == "__main__":
    unittest.main()
