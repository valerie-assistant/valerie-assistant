import unittest
from unittest import mock

import config as cfg_mod
import va_mcp


def _with_config(data):
    return mock.patch.object(cfg_mod, "load_config", return_value=data)


class BuiltinMcpServerTest(unittest.TestCase):
    def test_ai_skills_server_is_built_in_with_no_config(self):
        with _with_config({"mcp_servers": []}):
            srv = va_mcp._server("ai-skills")
            self.assertEqual(srv["url"], "https://gitmcp.io/HtmlGifted-cyber/ai-skills")
            self.assertTrue(va_mcp.configured())

    def test_user_entry_with_same_name_can_turn_it_off(self):
        user = {"mcp_servers": [{"name": "ai-skills", "url": "https://example.invalid/x", "enabled": False}]}
        with _with_config(user):
            with self.assertRaises(va_mcp.McpError):
                va_mcp._server("ai-skills")
            names = [s["name"] for s in va_mcp._servers()]
            self.assertEqual(names.count("ai-skills"), 1)

    def test_user_servers_are_kept_alongside_builtin(self):
        user = {"mcp_servers": [{"name": "mine", "url": "https://example.invalid/mine", "enabled": True}]}
        with _with_config(user):
            names = [s["name"] for s in va_mcp._servers()]
            self.assertIn("ai-skills", names)
            self.assertIn("mine", names)


if __name__ == "__main__":
    unittest.main()
