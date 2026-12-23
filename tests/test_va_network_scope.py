import unittest

import va_network as vn


class HomeNetworkScopeTest(unittest.TestCase):
    def test_home_addresses_allowed(self):
        for a in ("192.168.1.42", "10.0.0.5", "172.16.3.4", "127.0.0.1"):
            self.assertTrue(vn.is_home_network_address(a), a)

    def test_public_and_bad_addresses_refused(self):
        for a in ("8.8.8.8", "1.1.1.1", "203.0.113.9", "example.com", "", None, "::1", "999.1.1.1"):
            self.assertFalse(vn.is_home_network_address(a), a)


if __name__ == "__main__":
    unittest.main()
