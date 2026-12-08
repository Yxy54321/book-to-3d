#!/usr/bin/env python3
"""Smoke tests for cross-platform new-chapter.py."""
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_new_chapter():
    spec = importlib.util.spec_from_file_location("new_chapter", os.path.join(REPO_ROOT, "new-chapter.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class NewChapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="book-to-3d-test-")
        for sub in ("book", "book-style", "template"):
            shutil.copytree(os.path.join(REPO_ROOT, sub), os.path.join(self.tmp, sub))
        os.makedirs(os.path.join(self.tmp, "chapters"), exist_ok=True)
        self.mod = load_new_chapter()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_style_mode_creates_selection_and_start_files(self):
        dest = self.mod.create_project(self.tmp, "style", style="archival")
        self.assertTrue(os.path.exists(os.path.join(dest, "INPUT.md")))
        self.assertTrue(os.path.exists(os.path.join(dest, "START.md")))
        with open(os.path.join(self.tmp, "book-style", "SELECTION.json"), encoding="utf-8") as f:
            sel = json.load(f)
        self.assertEqual(sel["style"], "archival")

    def test_chapter_mode_generates_ch03_input_with_ports(self):
        dummy_pdf = os.path.join(self.tmp, "dummy.pdf")
        with open(dummy_pdf, "wb") as f:
            f.write(b"%PDF-1.4\n%%EOF\n")
        dest = self.mod.create_project(self.tmp, "3", style="archival", pdf_arg=dummy_pdf)
        self.assertTrue(dest.endswith("ch03-rejection"))
        with open(os.path.join(dest, "INPUT.md"), encoding="utf-8") as f:
            content = f.read()
        self.assertIn('"chapter_id": "3"', content)
        self.assertIn('"app_port": 4303', content)
        self.assertIn('"selected_style": "archival"', content)


if __name__ == "__main__":
    unittest.main()
