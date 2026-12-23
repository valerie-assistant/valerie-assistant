import json
import os
import tempfile
import unittest
from unittest import mock

import web_pin as wp
import va_security as vs


class PhoneSignInTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.patches = [mock.patch.object(wp, "PIN_FILE", os.path.join(self.d, "web_chat.json")),
                        mock.patch.object(wp, "SESSIONS_FILE", os.path.join(self.d, "web_sessions.json"))]
        for p in self.patches:
            p.start()
        with open(wp.SESSIONS_FILE, "w") as f:
            json.dump({"tok": {"expires": 9e12}}, f)

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_changing_pin_signs_every_phone_out(self):
        wp.save_pin("482915")
        self.assertFalse(os.path.exists(wp.SESSIONS_FILE))

    def test_sign_out_everyone_removes_saved_sessions(self):
        wp.sign_out_everyone()
        self.assertFalse(os.path.exists(wp.SESSIONS_FILE))
        wp.sign_out_everyone()  # nothing left to remove: must not fail


class ApkLookupTest(unittest.TestCase):
    def test_no_apk_gives_none(self):
        import valerie_web as v
        with mock.patch.object(v, "web_cfg", return_value={}), \
             mock.patch.object(v.cfg_mod, "DATA_DIR", tempfile.mkdtemp()):
            self.assertIsNone(v.apk_path())

    def test_owner_setting_wins_then_data_folder(self):
        import valerie_web as v
        d = tempfile.mkdtemp()
        mine = os.path.join(d, "mine.apk")
        open(mine, "wb").close()
        with mock.patch.object(v, "web_cfg", return_value={"apk_path": mine}):
            self.assertEqual(v.apk_path(), mine)
        data = os.path.join(d, "data")
        os.makedirs(os.path.join(data, "downloads"))
        open(os.path.join(data, "downloads", "valerie.apk"), "wb").close()
        with mock.patch.object(v, "web_cfg", return_value={}), mock.patch.object(v.cfg_mod, "DATA_DIR", data):
            self.assertEqual(os.path.basename(v.apk_path()), "valerie.apk")

    def test_no_absolute_home_path_in_the_server(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "app", "valerie_web.py"), encoding="utf-8").read()
        self.assertNotIn("local-app-wrapper", src)


class BackgroundStartTest(unittest.TestCase):
    def test_no_pin_means_no_phone_server(self):
        import valerie_web as v
        with mock.patch.object(v, "web_cfg", return_value={}):
            self.assertIsNone(v.start_in_background())


class PortCheckTest(unittest.TestCase):
    def test_open_risky_port_is_flagged(self):
        lines = vs.check_report([("0.0.0.0", 5555), ("127.0.0.1", 23)])
        self.assertTrue(any("Port 5555" in l for l in lines))
        self.assertFalse(any("Port 23" in l for l in lines))

    def test_clean_machine_says_so(self):
        self.assertEqual(vs.check_report([("127.0.0.1", 5555)]), ["No risky ports are open to your network."])

    def test_valerie_port_is_explained(self):
        self.assertTrue(any("8790" in l for l in vs.check_report([("0.0.0.0", 8790)])))


if __name__ == "__main__":
    unittest.main()
