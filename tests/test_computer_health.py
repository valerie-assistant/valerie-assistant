import json
import os
import tempfile
import unittest
from unittest import mock

import va_extras
import va_network
import tools


class ComputerHealthTest(unittest.TestCase):
    def setUp(self):
        self.guard = tempfile.mkdtemp()
        self.patches = [mock.patch.object(va_network, "_guard_dir", return_value=self.guard),
                        mock.patch.object(va_network, "_sh", return_value=""),
                        mock.patch.object(va_network, "_dash_status", return_value="/nonexistent")]
        for p in self.patches:
            p.start()
        self.ports = os.path.join(self.guard, "ports.json")
        self.startup = os.path.join(self.guard, "startup.json")

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_read_only_check_writes_nothing(self):
        out = va_network.security_check()
        self.assertIn("no saved normal yet", out)
        self.assertFalse(os.path.exists(self.ports))
        self.assertFalse(os.path.exists(self.startup))

    def test_security_accept_without_owner_returns_waiting_code_and_writes_nothing(self):
        with mock.patch.object(va_extras, "_PENDING_JOB", os.path.join(self.guard, "pending.json")):
            out = tools.execute_tool("security_accept", {}, None)
        self.assertIn("Waiting for your OK", out)
        self.assertIn("approve ", out)
        self.assertFalse(os.path.exists(self.ports))

    def test_owner_declines_nothing_changes(self):
        with mock.patch.object(tools, "CONFIRM", lambda t, x: False):
            out = tools.execute_tool("security_accept", {}, None)
        self.assertIn("Declined", out)
        self.assertFalse(os.path.exists(self.ports))

    def test_owner_approves_saves_baseline_once(self):
        with mock.patch.object(tools, "CONFIRM", lambda t, x: True):
            out = tools.execute_tool("security_accept", {}, None)
        self.assertIn("new normal", out)
        self.assertTrue(os.path.exists(self.ports))
        self.assertTrue(os.path.exists(self.startup))

    def test_model_cannot_redeem_a_code(self):
        # free_job_approve is only called by the chat layer for the owner's own typed text, never as a tool
        names = {t["name"] for t in tools.TOOL_SCHEMAS}
        self.assertIn("security_accept", names)
        self.assertNotIn("free_job_approve", names)

    def test_unsupported_repair_gives_guidance_not_action(self):
        out = va_network.repair_guidance("a slow disk")
        self.assertIn("I won't change anything", out)

    def test_unknown_tool_is_refused(self):
        out = tools.execute_tool("run_shell_command", {"command": "rm -rf /"}, None)
        self.assertNotIn("removed", out.lower())
        self.assertTrue(out)

    def test_unknown_approved_kind_refused(self):
        self.assertEqual(va_extras._run_approved("shell", {}), "Unknown kind of waiting action.")


if __name__ == "__main__":
    unittest.main()
