import datetime as dt
import json
import os
import tempfile
import unittest
from unittest import mock

import requests

import tools
import va_approval
import va_notify

SETTINGS = {"method": "ntfy", "topic": "fake-topic", "reply_topic": "fake-topic-r",
            "ntfy_server": "https://ntfy.example.test", "ntfy_token": ""}
PAYLOAD = {"project": "alpha", "task": "fix tests"}


class QuietHoursTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.patches = [mock.patch.object(va_notify, "DEFERRED", os.path.join(self.dir, "d.jsonl")),
                        mock.patch.object(va_notify, "_settings", return_value=dict(SETTINGS)),
                        mock.patch.object(va_notify, "_ntfy_send", return_value="sent"),
                        mock.patch.object(va_notify, "_log")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_routine_in_quiet_hours_is_deferred_not_sent(self):
        with mock.patch.object(va_notify, "_quiet_now", return_value=True):
            out = va_notify.notify("Email", "3 new")
        self.assertIn("I'll send this when they end", out)
        self.assertEqual(va_notify.deferred_count(), 1)
        va_notify._ntfy_send.assert_not_called()

    def test_urgent_bypasses_quiet_hours(self):
        with mock.patch.object(va_notify, "_quiet_now", return_value=True):
            va_notify.notify("Fire alarm", "now", urgent=True)
        va_notify._ntfy_send.assert_called_once()
        self.assertEqual(va_notify.deferred_count(), 0)

    def test_flush_waits_for_quiet_hours_to_end_then_sends_all(self):
        with mock.patch.object(va_notify, "_quiet_now", return_value=True):
            va_notify.notify("A", "one")
            va_notify.notify("B", "two")
        with mock.patch.object(va_notify, "_quiet_now", return_value=True):
            self.assertEqual(va_notify.flush_deferred(send=lambda it: None), 0)
        self.assertEqual(va_notify.deferred_count(), 2)
        sent = []
        with mock.patch.object(va_notify, "_quiet_now", return_value=False):
            self.assertEqual(va_notify.flush_deferred(send=sent.append), 2)
        self.assertEqual([s["title"] for s in sent], ["A", "B"])
        self.assertEqual(va_notify.deferred_count(), 0)


class ApprovalBindingTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "approvals.json")

    def test_approve_once_then_replay_is_refused(self):
        rid = va_approval.new("free_job", "run alpha", PAYLOAD, path=self.path)
        self.assertEqual(va_approval.answer(rid, "Approve", path=self.path), "approved")
        self.assertTrue(va_approval.consume(rid, "free_job", PAYLOAD, path=self.path))
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD, path=self.path))

    def test_denied_cannot_be_consumed(self):
        rid = va_approval.new("free_job", "run alpha", PAYLOAD, path=self.path)
        self.assertEqual(va_approval.answer(rid, "Deny", path=self.path), "denied")
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD, path=self.path))

    def test_expired_is_refused(self):
        rid = va_approval.new("free_job", "run alpha", PAYLOAD, ttl_min=10, path=self.path)
        later = dt.datetime.now() + dt.timedelta(minutes=11)
        with mock.patch.object(va_approval, "_now", return_value=later):
            self.assertEqual(va_approval.answer(rid, "yes", path=self.path), "expired")
            self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD, path=self.path))

    def test_changed_payload_or_kind_is_refused(self):
        rid = va_approval.new("free_job", "run alpha", PAYLOAD, path=self.path)
        va_approval.answer(rid, "yes", path=self.path)
        self.assertFalse(va_approval.consume(rid, "free_job", {"project": "beta", "task": "x"}, path=self.path))
        self.assertFalse(va_approval.consume(rid, "baseline", PAYLOAD, path=self.path))
        self.assertTrue(va_approval.consume(rid, "free_job", PAYLOAD, path=self.path))

    def test_unknown_id_is_refused(self):
        self.assertFalse(va_approval.consume("nope", "free_job", PAYLOAD, path=self.path))

    def test_no_model_tool_can_answer_or_consume_an_approval(self):
        names = {t["name"] for t in tools.TOOL_SCHEMAS}
        for bad in names:
            self.assertFalse("approv" in bad and bad != "ask_owner", bad)


class PhoneRoundTripTest(unittest.TestCase):
    """Fictional phone: the ntfy calls are replaced by in-memory stand-ins; no real device is involved."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.patches = [mock.patch.object(va_approval, "PATH", os.path.join(self.dir, "a.json")),
                        mock.patch.object(va_notify, "_settings", return_value=dict(SETTINGS)),
                        mock.patch.object(va_notify, "_log"),
                        mock.patch.object(va_notify, "POLL_EVERY", 0)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def _post(self, status=200):
        resp = mock.Mock(status_code=status)
        return mock.patch.object(va_notify.requests, "post", return_value=resp)

    def test_tap_approve_on_phone_allows_exactly_that_action_once(self):
        with self._post(), mock.patch.object(va_notify, "_poll_for", return_value="Approve"):
            state, rid = va_notify.ask_approval("free_job", "Run alpha: fix tests", PAYLOAD, timeout_min=1)
        self.assertEqual(state, "approved")
        self.assertTrue(va_approval.consume(rid, "free_job", PAYLOAD))
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD))

    def test_tap_deny_blocks_the_action(self):
        with self._post(), mock.patch.object(va_notify, "_poll_for", return_value="Deny"):
            state, rid = va_notify.ask_approval("free_job", "Run alpha", PAYLOAD, timeout_min=1)
        self.assertEqual(state, "denied")
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD))

    def test_phone_offline_nothing_approved(self):
        with mock.patch.object(va_notify.requests, "post", side_effect=requests.ConnectionError()):
            state, rid = va_notify.ask_approval("free_job", "Run alpha", PAYLOAD, timeout_min=1)
        self.assertEqual(state, "not-sent")
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD))

    def test_no_answer_expires(self):
        with self._post(), mock.patch.object(va_notify, "_poll_for", return_value=None):
            state, rid = va_notify.ask_approval("free_job", "Run alpha", PAYLOAD, timeout_min=0.0005)
        self.assertEqual(state, "expired")
        self.assertFalse(va_approval.consume(rid, "free_job", PAYLOAD))

    def test_ask_owner_answer_is_not_an_approval(self):
        with self._post(), mock.patch.object(va_notify, "_poll_for", return_value="Yes"):
            out = va_notify.ask_owner("Delete the folder?", timeout_min=1)
        self.assertIn("does not approve any action", out)


if __name__ == "__main__":
    unittest.main()
