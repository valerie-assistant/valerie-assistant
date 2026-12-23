import datetime as dt
import os
import tempfile
import unittest

import va_interview as vi


class InterviewTest(unittest.TestCase):
    def setUp(self):
        vi.reset_session()
        self.d = tempfile.mkdtemp()
        self.cfg = {"interview_dir": self.d}

    def tearDown(self):
        vi.reset_session()

    def _transcripts(self):
        return [f for f in os.listdir(self.d) if f.startswith("INTERVIEW-") and f.endswith(".md")]

    def test_works_without_any_developer_flag(self):
        reply = vi.handle_message({}, "interview me about gardening")
        self.assertIsNotNone(reply)
        self.assertTrue(vi.is_active())
        vi.reset_session()

    def test_topic_start_asks_generic_questions(self):
        reply = vi.handle_message(self.cfg, "interview me about Container gardening")
        self.assertIn("Question 1/8", reply)
        self.assertIn("Container gardening", reply)
        for q in vi.generate_questions("x"):
            self.assertNotIn("book", q.lower())
            self.assertNotIn("author", q.lower())
        self.assertNotIn("the interviewer", reply)
        self.assertNotIn("Jeremy", reply)

    def test_question_flow_skip_and_end(self):
        vi.handle_message(self.cfg, "interview me about Container gardening")
        reply2 = vi.handle_message(self.cfg, "It is about small spaces.")
        self.assertIn("Question 2", reply2)
        reply3 = vi.handle_message(self.cfg, "skip")
        self.assertIn("Question 3", reply3)
        reply4 = vi.handle_message(self.cfg, "end interview")
        self.assertIn("ended early", reply4)
        self.assertFalse(vi.is_active())
        self.assertEqual(len(self._transcripts()), 1)

    def test_file_start_reads_questions_in_order_and_skips_blank_and_comment_lines(self):
        qfile = os.path.join(self.d, "my-questions.txt")
        with open(qfile, "w", encoding="utf-8") as f:
            f.write("# comment line\n\nFirst question?\n   \nSecond question?\n")
        reply = vi.handle_message(self.cfg, f"interview me using {qfile}")
        self.assertIn("[Question 1/2] First question?", reply)
        reply2 = vi.handle_message(self.cfg, "answer one")
        self.assertIn("[Question 2/2] Second question?", reply2)
        vi.handle_message(self.cfg, "answer two")
        self.assertFalse(vi.is_active())
        content = open(os.path.join(self.d, self._transcripts()[0]), encoding="utf-8").read()
        self.assertIn("Q1: First question?", content)
        self.assertIn("A2: answer two", content)
        self.assertNotIn("comment line", content)

    def test_missing_file_starts_nothing(self):
        reply = vi.handle_message(self.cfg, "interview me using /no/such/file.txt")
        self.assertIn("can't find", reply)
        self.assertFalse(vi.is_active())

    def test_empty_file_starts_nothing(self):
        qfile = os.path.join(self.d, "empty.txt")
        with open(qfile, "w", encoding="utf-8") as f:
            f.write("# only a comment\n\n")
        reply = vi.handle_message(self.cfg, f"interview me using {qfile}")
        self.assertIn("no questions", reply)
        self.assertFalse(vi.is_active())

    def test_transcript_header_uses_persona_and_interviewee(self):
        cfg = {"interview_dir": self.d, "interview_persona": "Valerie",
               "interviewee_name": "Sam Rivera"}
        vi.handle_message(cfg, "interview me about Python")
        vi.handle_message(cfg, "Answer one")
        vi.handle_message(cfg, "end interview")
        content = open(os.path.join(self.d, self._transcripts()[0]), encoding="utf-8").read()
        self.assertIn("Valerie interviews Sam Rivera: Python", content)
        self.assertIn("Q1:", content)
        self.assertIn("Answer one", content)

    def test_default_header_when_no_names_set(self):
        vi.handle_message(self.cfg, "interview me about Python")
        vi.handle_message(self.cfg, "end interview")
        content = open(os.path.join(self.d, self._transcripts()[0]), encoding="utf-8").read()
        self.assertIn("Valerie interviews the interviewee: Python", content)

    def test_no_overwrite_existing_file(self):
        date_str = dt.datetime.now().strftime("%Y-%m-%d")
        existing_name = f"INTERVIEW-{date_str}-testing.md"
        with open(os.path.join(self.d, existing_name), "w", encoding="utf-8") as f:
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
