import unittest
import urllib.error

import va_update_check as uc


class UpdateCheckTest(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(uc.parse_version("3.1.3"), (3, 1, 3))
        self.assertEqual(uc.parse_version("3.1.4~dev1"), (3, 1, 4))
        self.assertIsNone(uc.parse_version("unknown"))

    def test_newer_remote_means_update(self):
        r = uc.check_for_update(current="3.1.3", fetch=lambda: "3.1.4")
        self.assertTrue(r["update_available"])
        self.assertIsNone(r["error"])
        self.assertIn("3.1.4", uc.describe(r))

    def test_same_or_older_remote_means_no_update(self):
        self.assertFalse(uc.check_for_update(current="3.1.3", fetch=lambda: "3.1.3")["update_available"])
        self.assertFalse(uc.check_for_update(current="3.1.4", fetch=lambda: "3.1.3")["update_available"])

    def test_dev_build_is_not_offered_an_older_release(self):
        r = uc.check_for_update(current="3.1.4~dev1", fetch=lambda: "3.1.3")
        self.assertFalse(r["update_available"])

    def test_offline_returns_message_not_exception(self):
        def offline():
            raise urllib.error.URLError("no network")
        r = uc.check_for_update(current="3.1.3", fetch=offline)
        self.assertFalse(r["update_available"])
        self.assertIn("Could not reach GitHub", r["error"])
        self.assertIn("Could not reach GitHub", uc.describe(r))

    def test_bad_remote_file_is_reported(self):
        def bad():
            raise ValueError("version file has no VERSION line")
        r = uc.check_for_update(current="3.1.3", fetch=bad)
        self.assertIsNotNone(r["error"])

    def test_missing_remote_file_says_so(self):
        def missing():
            raise urllib.error.HTTPError("u", 404, "Not Found", None, None)
        r = uc.check_for_update(current="3.1.3", fetch=missing)
        self.assertIn("error (404)", r["error"])

    def test_version_line_regex(self):
        self.assertEqual(uc._VERSION_LINE.search('VERSION = "3.2.0"\n').group(1), "3.2.0")
        self.assertIsNone(uc._VERSION_LINE.search("# nothing here"))


if __name__ == "__main__":
    unittest.main()
