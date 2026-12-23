import unittest
from unittest import mock

import va_network
import va_security

NEIGH = """192.168.1.1 dev wlan0 lladdr aa:bb:cc:00:00:01 REACHABLE
192.168.1.20 dev wlan0 lladdr aa:bb:cc:00:00:20 STALE
192.168.1.30 dev wlan0 lladdr aa:bb:cc:00:00:30 STALE
192.168.1.40 dev wlan0  FAILED
fe80::1 dev wlan0 lladdr aa:bb:cc:00:00:99 STALE
"""


class PortRuleTest(unittest.TestCase):
    def test_localhost_ports_are_ignored(self):
        self.assertEqual(va_security.unexpected_ports([("127.0.0.1", 5432)], {}), [])

    def test_open_port_not_expected_is_flagged(self):
        out = va_security.unexpected_ports([("0.0.0.0", 8000), ("0.0.0.0", 8790)], {})
        self.assertEqual(out, [("0.0.0.0", 8000), ("0.0.0.0", 8790)])

    def test_expected_port_is_not_flagged(self):
        cfg = {"security": {"expected_ports": [8790]}}
        self.assertEqual(va_security.unexpected_ports([("0.0.0.0", 8790)], cfg), [])

    def test_no_config_means_nothing_is_expected(self):
        self.assertEqual(va_security.expected_ports({}), set())


class DeviceRuleTest(unittest.TestCase):
    def test_neighbours_parsed_and_failed_entries_dropped(self):
        devs = va_security.neighbours(NEIGH)
        ips = [ip for ip, _ in devs]
        self.assertIn("192.168.1.1", ips)
        self.assertNotIn("192.168.1.40", ips)     # FAILED has no lladdr
        self.assertNotIn("fe80::1", ips)          # IPv6 link-local ignored

    def test_known_devices_are_not_flagged(self):
        devs = va_security.neighbours(NEIGH)
        cfg = {"security": {"known_devices": ["AA:BB:CC:00:00:01", "aa:bb:cc:00:00:20"]}}
        flagged = va_security.unknown_devices(devs, cfg)
        self.assertEqual(flagged, [("192.168.1.30", "aa:bb:cc:00:00:30")])

    def test_no_known_list_flags_everything(self):
        devs = va_security.neighbours(NEIGH)
        self.assertEqual(len(va_security.unknown_devices(devs, {})), len(devs))


class SecurityCheckReportTest(unittest.TestCase):
    def test_report_uses_config_not_personal_files(self):
        cfg = {"security": {"expected_ports": [8790], "known_devices": []}}
        with mock.patch.object(va_network, "_guard_dir", return_value=tempfile_dir()), \
             mock.patch.object(va_network, "_sh", return_value=""), \
             mock.patch.object(va_security, "listening_ports", return_value=[("0.0.0.0", 8000)]), \
             mock.patch.object(va_security, "neighbours", return_value=[("192.168.1.9", "aa:bb:cc:00:00:09")]), \
             mock.patch("config.load_config", return_value=cfg):
            out = va_network.security_check()
        self.assertIn("8000", out)
        self.assertIn("192.168.1.9", out)


def tempfile_dir():
    import tempfile
    return tempfile.mkdtemp()


if __name__ == "__main__":
    unittest.main()
