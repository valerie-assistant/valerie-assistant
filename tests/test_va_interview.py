import os
import tempfile
import unittest
import datetime as dt

import va_interview as vi


class AuthorInterviewTest(unittest.TestCase):
    def setUp(self):
        vi.reset_session()
        self.d = tempfile.mkdtemp()
        self.cfg = {
            "dev_author_interview": True,
            "developer": {
                "author_interview_dir": self.d
            }
        }
        self.cfg_off = {"dev_author_interview": False}

    def tearDown(self):
        vi.reset_session()

    def test_flag_off_does_nothing(self):
        res = vi.handle_message(self.cfg_off, "interview me about The Tire Kicker's Guide to AI")
        self.assertIsNone(res)
        self.assertFalse(vi.is_active())

    def test_question_flow_skip_and_end(self):
        # Start interview
        reply1 = vi.handle_message(self.cfg, "interview me about The Tire Kicker's Guide to AI")
        self.assertIsNotNone(reply1)
        self.assertIn("the interviewer", reply1)
        self.assertTrue(vi.is_active())

        # Answer question 1
        reply2 = vi.handle_message(self.cfg, "The book is about building AI agents pragmatically.")
        self.assertIsNotNone(reply2)
        self.assertIn("Question 2", reply2)

        # Skip question 2
        reply3 = vi.handle_message(self.cfg, "skip")
        self.assertIsNotNone(reply3)
        self.assertIn("Question 3", reply3)

        # End interview early
        reply4 = vi.handle_message(self.cfg, "end interview")
        self.assertIsNotNone(reply4)
        self.assertIn("ended early", reply4)
        self.assertIn("Saved author interview transcript", reply4)
        self.assertFalse(vi.is_active())

        # Check transcript file exists in temp dir
        files = os.listdir(self.d)
        self.assertTrue(any(f.startswith("INTERVIEW-") and f.endswith(".md") for f in files))

    def test_transcript_content_and_order(self):
        vi.handle_message(self.cfg, "interview me about Python")
        vi.handle_message(self.cfg, "Answer one")
        vi.handle_message(self.cfg, "Answer two")
        vi.handle_message(self.cfg, "end interview")

        files = os.listdir(self.d)
        md_files = [f for f in files if f.endswith(".md")]
        self.assertTrue(len(md_files) > 0)

        path = os.path.join(self.d, md_files[0])
        with open(path, encoding="utf-8") as f:
            content = f.read()

        self.assertIn("a private interviewer persona: Python", content)
        self.assertIn("Q1:", content)
        self.assertIn("Answer one", content)
        self.assertIn("Q2:", content)
        self.assertIn("Answer two", content)

    def test_no_overwrite_existing_file(self):
        date_str = dt.datetime.now().strftime("%Y-%m-%d")
        existing_name = f"INTERVIEW-{date_str}-testing.md"
        existing_path = os.path.join(self.d, existing_name)
        with open(existing_path, "w", encoding="utf-8") as f:
            f.write("existing content")

        vi.handle_message(self.cfg, "interview me about Testing")
        vi.handle_message(self.cfg, "First answer")
        vi.handle_message(self.cfg, "end interview")

        files = sorted(os.listdir(self.d))
        self.assertIn(existing_name, files)
        new_files = [f for f in files if f != existing_name and f.endswith(".md")]
        self.assertEqual(len(new_files), 1)
        self.assertTrue(new_files[0].endswith("-2.md"))


if __name__ == "__main__":
    unittest.main()
