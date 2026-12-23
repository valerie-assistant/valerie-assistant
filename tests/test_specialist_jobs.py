import os
import subprocess
import tempfile
import unittest
from unittest import mock

import va_extras
import va_jobs
import va_specialists


class JobLedgerTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "jobs.json")
        self.p = mock.patch.object(va_jobs, "LEDGER", self.path)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_duplicate_active_job_is_refused(self):
        va_jobs.create("work", "specialist", "seo: audit page")
        with self.assertRaises(va_jobs.JobError):
            va_jobs.create("work", "specialist", "seo:   AUDIT page")   # same task, spacing/case ignored

    def test_same_task_in_other_workspace_is_allowed(self):
        va_jobs.create("work", "specialist", "seo: audit page")
        va_jobs.create("home", "specialist", "seo: audit page")

    def test_only_one_free_job_runs_at_a_time(self):
        j = va_jobs.create("work", "free_job", "alpha: fix tests", project="alpha")
        va_jobs.update(j["id"], status="running", pid=99999)
        with self.assertRaises(va_jobs.JobError):
            va_jobs.create("work", "free_job", "beta: docs", project="beta")

    def test_cancel_stops_running_group_and_marks_cancelled(self):
        j = va_jobs.create("work", "free_job", "alpha: x", project="alpha")
        va_jobs.update(j["id"], status="running", pid=4242)
        with mock.patch.object(va_jobs.os, "killpg") as kill:
            msg = va_jobs.cancel(j["id"], "work")
        kill.assert_called_once()
        self.assertIn("Cancelled", msg)
        self.assertEqual(va_jobs.get(j["id"])["status"], "cancelled")

    def test_cancel_is_workspace_scoped(self):
        j = va_jobs.create("work", "specialist", "seo: a")
        self.assertIn("No job", va_jobs.cancel(j["id"], "home"))

    def test_finished_free_job_is_reconciled(self):
        j = va_jobs.create("work", "free_job", "alpha: x", project="alpha")
        va_jobs.update(j["id"], status="running", pid=999999)
        va_jobs.reconcile()
        self.assertEqual(va_jobs.get(j["id"])["status"], "done")

    def test_corrupt_ledger_moved_aside(self):
        open(self.path, "w").write("{bad")
        self.assertEqual(va_jobs.list_jobs("work"), [])
        self.assertTrue([f for f in os.listdir(os.path.dirname(self.path)) if "corrupt" in f])


class SpecialistRoutingTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "jobs.json")
        self.patches = [mock.patch.object(va_jobs, "LEDGER", self.path),
                        mock.patch.object(va_specialists, "_index", return_value=[{"name": "seo", "file": "/x"}]),
                        mock.patch.object(va_specialists, "_resolve", return_value={"name": "seo", "file": "/x"}),
                        mock.patch.object(va_specialists, "_read", return_value=("", "You are an SEO expert.")),
                        mock.patch.object(va_specialists, "_ask_omniroute", return_value="omni answer"),
                        mock.patch.object(va_specialists, "_ask_ollama", return_value="local answer")]
        self.mocks = [p.start() for p in self.patches]
        self.cfg = {"active_provider": "omniroute", "omniroute": {"model": "free-chain"}, "specialists": {}}

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_unlisted_omniroute_model_is_never_called(self):
        out = va_specialists.run_specialist("seo", "check my title", self.cfg, workspace="work")
        self.mocks[4].assert_not_called()          # _ask_omniroute
        self.assertIn("local answer", out)
        self.assertIn("job-1", out)

    def test_listed_free_model_is_used(self):
        self.cfg["specialists"] = {"free_models": ["free-chain"]}
        out = va_specialists.run_specialist("seo", "check my title", self.cfg, workspace="work")
        self.assertIn("omni answer", out)

    def test_failure_marks_job_failed(self):
        self.mocks[5].side_effect = RuntimeError("Ollama down")
        self.cfg["active_provider"] = "ollama"
        out = va_specialists.run_specialist("seo", "check", self.cfg, workspace="work")
        self.assertIn("failed", out)
        self.assertEqual(va_jobs.get("job-1")["status"], "failed")

    def test_duplicate_specialist_task_is_refused_while_active(self):
        j = va_jobs.create("work", "specialist", "seo: check my title")
        va_jobs.update(j["id"], status="running")
        out = va_specialists.run_specialist("seo", "check my title", self.cfg, workspace="work")
        self.assertIn("Not started", out)


class FreeJobGuardTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.mkdtemp()
        for name in ("alpha", "beta"):
            os.makedirs(os.path.join(home, "Documents", "Projects", name))
        self.patches = [mock.patch.object(va_extras, "HOME", home),
                        mock.patch.object(va_extras.shutil, "which", return_value="/bin/echo"),
                        mock.patch.object(va_extras.subprocess, "run",
                                          return_value=subprocess.CompletedProcess([], 1, "", "")),
                        mock.patch.object(va_jobs, "LEDGER", os.path.join(home, "jobs.json"))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_unapproved_project_is_refused(self):
        with mock.patch.object(va_extras.cfg_mod, "load_config", return_value={"free_jobs": {"approved_projects": ["alpha"]}}):
            with self.assertRaises(va_extras.ExtraError):
                va_extras._free_job_check("beta", "task")

    def test_approved_project_passes(self):
        with mock.patch.object(va_extras.cfg_mod, "load_config", return_value={"free_jobs": {"approved_projects": ["alpha"]}}):
            self.assertEqual(va_extras._free_job_check("alpha", "task"), "alpha")

    def test_owner_approval_is_required_on_desktop(self):
        with mock.patch.object(va_extras.cfg_mod, "load_config", return_value={}):
            with self.assertRaises(va_extras.ExtraError):
                va_extras.free_job("alpha", "task", confirm=lambda t, x: False)

    def test_phone_path_queues_with_one_time_code_and_no_job_yet(self):
        with mock.patch.object(va_extras.cfg_mod, "load_config", return_value={}), \
             mock.patch.object(va_extras, "_PENDING_JOB", os.path.join(tempfile.mkdtemp(), "p.json")):
            out = va_extras.free_job("alpha", "task", confirm=None, workspace="work")
        self.assertIn("approve ", out)
        self.assertEqual(va_jobs.list_jobs("work"), [])


if __name__ == "__main__":
    unittest.main()
