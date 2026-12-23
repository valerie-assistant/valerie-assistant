import json
import os
import tempfile
import unittest
from unittest import mock

import web_pin as wp


class WebPinTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.patch = mock.patch.object(wp, "PIN_FILE", os.path.join(self.d, "web_chat.json"))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_no_pin_means_nothing_checks(self):
        self.assertFalse(wp.has_pin())
        self.assertFalse(wp.check_pin("123456"))

    def test_weak_pins_refused(self):
        self.assertIsNotNone(wp.pin_problem("1234", "1234"))      # too short
        self.assertIsNotNone(wp.pin_problem("12ab56", "12ab56"))  # not digits
        self.assertIsNotNone(wp.pin_problem("123456", "654321"))  # no match
        self.assertIsNone(wp.pin_problem("123456", "123456"))

    def test_save_then_check(self):
        wp.save_pin("482915")
        self.assertTrue(wp.has_pin())
        self.assertTrue(wp.check_pin("482915"))
        self.assertFalse(wp.check_pin("482916"))

    def test_pin_is_not_stored_in_plain_text(self):
        wp.save_pin("482915")
        raw = open(wp.PIN_FILE, encoding="utf-8").read()
        self.assertNotIn("482915", raw)
        self.assertIn("pin_hash", json.loads(raw))
        self.assertEqual(oct(os.stat(wp.PIN_FILE).st_mode & 0o777), "0o600")

    def test_changing_pin_keeps_extension_pairing(self):
        wp.write_web_cfg({"ext_token_hash": "abc"})
        wp.save_pin("482915")
        self.assertEqual(wp.web_cfg().get("ext_token_hash"), "abc")

    def test_save_refuses_weak_pin(self):
        with self.assertRaises(ValueError):
            wp.save_pin("123")
        self.assertFalse(wp.has_pin())


if __name__ == "__main__":
    unittest.main()
