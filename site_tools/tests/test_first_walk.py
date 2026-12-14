from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from first_walk import STOPS, enhance, render_walk
from validate_site import Page

HOME = '<head></head><nav></nav><h1>Home</h1>Four are free.<h2 id="support">Support</h2>'


class WalkTests(unittest.TestCase):
    def test_free_set(self):
        self.assertEqual([(s[1], s[2], s[3]) for s in STOPS], [
            (1964, "Paper Terminal", "Terminal Room"), (1984, "One-Bit Desktop", "Study"),
            (1992, "Grey Bevel", "Office"), (1996, "Tabbed Cream", "Office")])

    def test_local_compare(self):
        html = enhance(HOME)
        self.assertEqual(html.count("<details "), 4)
        self.assertEqual(html.count(" open>"), 1)
        self.assertNotIn("<script", html)
        self.assertNotIn("https:", html)
        self.assertIn('href="#first-walk"', html)
        page = Page()
        page.feed(html)
        self.assertFalse(page.duplicates)
        self.assertTrue({"first-walk", "walk-question"} <= page.ids)

    def test_reapply(self):
        self.assertEqual(enhance(enhance(HOME)), enhance(HOME))

    def test_drift(self):
        for html in [HOME * 2, HOME.replace("Four", "Three"), HOME + '<p id="walk-ink">']:
            with self.assertRaises(ValueError):
                enhance(html)

    def test_escape(self):
        part = render_walk([('a"', 1, '<b>', 'A & B', '</summary>')])
        self.assertIn('&lt;b&gt;', part)
        self.assertIn('A &amp; B', part)
        self.assertIn('a&quot;', part)
        self.assertEqual(part.count("</summary>"), 1)

    @patch.dict("os.environ", RETRO_WALK_OFF="1")
    def test_off(self):
        self.assertEqual(enhance(HOME), HOME)
