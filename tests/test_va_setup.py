import json
import os
import tempfile
import unittest

import va_interview as vi
import va_setup as vs


class SetupInterviewTest(unittest.TestCase):
    def setUp(self):
        vi.reset_session()
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "setup_answers.json")
        self.cfg = {"interview_dir": self.d}

    def tearDown(self):
        vi.reset_session()

    def test_five_questions_asked_in_order_and_saved(self):
        finished = []
        first = vi.start_custom(vs.SETUP_TOPIC, vs.SETUP_QUESTIONS, cfg=self.cfg,
                                on_finish=lambda qa: finished.append(qa))
        self.assertIn("[Question 1/5]", first)
        replies = []
        for answer in ["Help with notes", "yes", "mail and calendar", "yes", "nothing else"]:
            replies.append(vi.handle_message(self.cfg, answer))
        self.assertIn("Interview complete", replies[-1])
        self.assertEqual(len(finished), 1)
        self.assertEqual(len(finished[0]), 5)
        vs.save_answers(finished[0], path=self.path)
        data = vs.load_answers(path=self.path)
        self.assertEqual(data["questions"]["1"]["answer"], "Help with notes")
        self.assertEqual(data["questions"]["5"]["question"], vs.SETUP_QUESTIONS[4])

    def test_skipped_answer_saved_as_empty(self):
        pairs = [("q1", "(Skipped)"), ("q2", "yes")]
        vs.save_answers(pairs, path=self.path)
        data = vs.load_answers(path=self.path)
        self.assertEqual(data["questions"]["1"]["answer"], "")
        self.assertEqual(data["questions"]["2"]["answer"], "yes")

    def test_refuses_to_save_password_or_token_keys(self):
        with self.assertRaises(ValueError):
            vs._check_no_secrets({"questions": {"1": {"password": "x"}}})
        with self.assertRaises(ValueError):
            vs._check_no_secrets({"api_token": "x"})

    def test_clear_answers(self):
        vs.save_answers([("q", "a")], path=self.path)
        self.assertTrue(vs.clear_answers(path=self.path))
        self.assertIsNone(vs.load_answers(path=self.path))
        self.assertFalse(vs.clear_answers(path=self.path))

    def test_recommendation_mentions_composio_and_no_passwords(self):
        self.assertIn("Composio", vs.RECOMMENDATION)
        self.assertIn("never sees your passwords", vs.RECOMMENDATION)


if __name__ == "__main__":
    unittest.main()
