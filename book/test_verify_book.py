#!/usr/bin/env python3
"""Unit tests for book/verify_book.py OCR chapter detection and safe fallback behavior."""
import json
import os
import unittest

import verify_book as vb

HERE = os.path.dirname(os.path.abspath(__file__))


class VerifyBookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, "chapter-map.json"), encoding="utf-8") as f:
            cls.ref = json.load(f)
        cls.ch3 = next(c for c in cls.ref["chapters"] if c["id"] == "3")
        cls.ch21 = next(c for c in cls.ref["chapters"] if c["id"] == "21")

    def test_standard_chapter_opening(self):
        page = "3\nREJECTION\n“I was definitely thinking I was right the whole time.”\nBody text..."
        self.assertTrue(vb.is_chapter_start(page, self.ch3))

    def test_ocr_dropped_number_and_pipe_for_i(self):
        page = "REJECTION\n“| WAS DEFINITELY THINKING | WAS RIGHT\nTHE WHOLE TIME.”\nIn 1989..."
        self.assertTrue(vb.is_chapter_start(page, self.ch3))

    def test_running_header_is_not_chapter_start(self):
        page = "REJECTION\nnamed for him. That phone number rang his office at Bell Labs..."
        self.assertFalse(vb.is_chapter_start(page, self.ch3))

    def test_contents_page_is_not_chapter_start(self):
        page = "CONTENTS\n3\nREJECTION\n“I was definitely thinking I was right the whole time.”"
        self.assertFalse(vb.is_chapter_start(page, self.ch3))

    def test_ocr_x_factor_heading(self):
        page = "xX FACTOR\n“HISTORY IS GOING TO REPEAT ITSELF, | THINK.”\nOpening..."
        self.assertTrue(vb.is_chapter_start(page, self.ch21))

    def test_unlocated_chapter_does_not_keep_stale_reference_pages(self):
        pages = [
            "PROLOGUE\nTHE MAN WHO\nDIDN'T SIT DOWN\nDecember 2012",
            "Body of prologue",
            "GENESIS\n“FRANKENSTEIN MONSTER DESIGNED\nBY NAVY THAT THINKS.”",
            "Body of ch1",
            "NOTES\nPROLOGUE: notes\nCHAPTER 1: GENESIS\nnotes",
        ]
        out, problems = vb.locate_chapters(pages, self.ref)
        ch1 = next(c for c in out["chapters"] if c["id"] == "1")
        ch3 = next(c for c in out["chapters"] if c["id"] == "3")
        self.assertEqual(ch1["body_pages"], [3, 4])
        self.assertIsNone(ch3["body_pages"])
        self.assertIsNone(ch3["notes_pages"])
        self.assertEqual(out["pdf_pages_total"], len(pages))
        self.assertTrue(any("3：" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
