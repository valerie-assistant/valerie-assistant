import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import numpy as np

import va_docs
import va_library


class LibraryStatesTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.zim = os.path.join(self.d, "wikipedia_en_2024-01.zim")
        open(self.zim, "wb").close()

    def test_offline_says_nothing_was_searched(self):
        with mock.patch.object(va_library, "_ensure_running", return_value=(False, "down")):
            out = va_library.search_library("gardening")
        self.assertIn("offline, so nothing was searched", out)

    def test_no_packs_says_nothing_was_searched(self):
        with mock.patch.object(va_library, "_ensure_running", return_value=(True, "")), \
             mock.patch.object(va_library, "_zim_files", return_value=[]):
            out = va_library.search_library("gardening")
        self.assertIn("No offline packs", out)

    def test_no_results_is_not_called_a_fact(self):
        with mock.patch.object(va_library, "_ensure_running", return_value=(True, "")), \
             mock.patch.object(va_library, "_zim_files", return_value=[self.zim]), \
             mock.patch.object(va_library, "_search_hits", return_value=[]):
            out = va_library.search_library("zzz")
        self.assertIn("That means these packs don't have it", out)

    def test_hits_carry_pack_name_and_date_from_disk(self):
        hit = {"title": "Tomato", "snippet": "A fruit.", "url": "http://127.0.0.1:1/content/wikipedia_en/Tomato"}
        with mock.patch.object(va_library, "_ensure_running", return_value=(True, "")), \
             mock.patch.object(va_library, "_zim_files", return_value=[self.zim]), \
             mock.patch.object(va_library, "_search_hits", return_value=[hit]):
            out = va_library.search_library("tomato")
        self.assertIn("wikipedia_en_2024-01.zim", out)
        self.assertIn("pack date: 2024-01", out)

    def test_unknown_book_is_reported_not_invented(self):
        with mock.patch.object(va_library, "_zim_files", return_value=[self.zim]):
            info = va_library.pack_info("")
        self.assertIsNone(info["pack"])
        self.assertEqual(info["note"], "source pack unknown")
        with mock.patch.object(va_library, "_zim_files", return_value=[self.zim]):
            self.assertIn("not on disk", va_library.pack_info("othermissing")["note"])


class DocsProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.folder = os.path.join(self.d, "approved")
        self.outside = os.path.join(self.d, "private")
        os.makedirs(self.folder)
        os.makedirs(self.outside)
        self.a = os.path.join(self.folder, "notes.txt")
        self.b = os.path.join(self.outside, "secret.txt")
        for p in (self.a, self.b):
            open(p, "w").write("text")
        self.db = os.path.join(self.d, "docs.sqlite")
        self.patches = [mock.patch.object(va_docs, "DB_PATH", self.db),
                        mock.patch.object(va_docs, "_settings", return_value={
                            "folders": [self.folder], "embed_model": "m", "ollama_host": "x",
                            "max_file_mb": 5, "extensions": [".txt"]}),
                        mock.patch.object(va_docs, "_embed", return_value=np.array([[1.0, 0.0]], dtype=np.float32))]
        for p in self.patches:
            p.start()
        con = va_docs._db()
        vec = np.array([1.0, 0.0], dtype=np.float32).tobytes()
        con.execute("INSERT INTO files VALUES (?,?,?,?)", (self.a, os.path.getmtime(self.a), 4, 1))
        con.execute("INSERT INTO chunks (path,pos,text,vec) VALUES (?,?,?,?)", (self.a, 0, "approved text", vec))
        con.execute("INSERT INTO chunks (path,pos,text,vec) VALUES (?,?,?,?)", (self.b, 0, "private text", vec))
        con.commit()
        con.close()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_only_approved_folder_is_searched(self):
        out = va_docs.search_docs("anything")
        self.assertIn("approved text", out)
        self.assertNotIn("private", out)

    def test_source_date_and_current_state(self):
        out = va_docs.search_docs("anything")
        self.assertIn("indexed copy is current", out)
        self.assertRegex(out, r"file dated \d{4}-\d{2}-\d{2}")

    def test_changed_file_is_flagged_stale(self):
        os.utime(self.a, (os.path.getmtime(self.a) + 100, os.path.getmtime(self.a) + 100))
        self.assertIn("changed since indexing", va_docs.search_docs("anything"))

    def test_missing_file_is_flagged(self):
        os.remove(self.a)
        self.assertIn("no longer exists", va_docs.search_docs("anything"))

    def test_weak_match_is_labelled_low_confidence(self):
        with mock.patch.object(va_docs, "_embed", return_value=np.array([[0.0, 1.0]], dtype=np.float32)):
            out = va_docs.search_docs("anything")
        self.assertIn("Low confidence", out)


if __name__ == "__main__":
    unittest.main()
