import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from answer_pass import BASE, OLD_TITLE, OLD_DESCRIPTION, TITLE, DESCRIPTION, enhance
from validate_site import Page

HOME = ('<head>' + OLD_TITLE + OLD_DESCRIPTION + '</head><h1>Retro Computer</h1>'
        '<h2>Common questions</h2><ul><li><strong>The assistant.</strong> '
        'a cloud provider with your own API key (Pro).</li>'
        '<li><strong>Games.</strong> the arrow keys with X and Z.</li><li>Keep me</li></ul>')


class AnswerTests(unittest.TestCase):
    def test_meta(self):
        h = enhance(HOME)
        self.assertEqual(h.count("<title>"), 1)
        self.assertEqual(h.count('name="description"'), 1)
        graph = json.loads(h.split('id="answer-page">')[1].split('</script>')[0])
        self.assertEqual((graph["url"], graph["name"], graph["description"]), (BASE, TITLE, DESCRIPTION))
        self.assertEqual(graph["about"]["name"], "Retro Computer")
        self.assertNotIn("offers", graph["about"])
        self.assertNotIn("aggregateRating", h)
        self.assertNotIn("FAQPage", h)
        self.assertEqual(enhance(h), h)

    def test_visible(self):
        h = enhance(HOME)
        self.assertIn("Can I chat offline?", h)
        self.assertIn("goes to that provider", h)
        self.assertIn("on-screen pad", h)
        self.assertIn("arrow keys, X and Z", h)
        self.assertIn("<li>Keep me</li>", h)

    def test_nav_not_fetch(self):
        page = Page()
        page.feed(enhance(HOME) + '<link rel="stylesheet" href="https://example.invalid/x.css">')
        self.assertEqual(page.links, [(BASE, "nav"), ("https://example.invalid/x.css", "resource")])
        self.assertTrue({"offline-chat", "play-controls"} <= page.ids)

    def test_canonical_exception_is_narrow(self):
        for extra, href in [(' media="x"', BASE), ("", BASE + "unexpected/"), ("", "https://example.invalid")]:
            page = Page()
            page.feed(f'<link rel="canonical"{extra} href="{href}">')
            self.assertEqual(page.links, [(href, "resource")])

    def test_conflicts(self):
        for tag in ['<meta name="robots" content="NOINDEX">', '<link rel="Canonical" href="/">',
                    '<script type="application/ld+json"></script>', '<p id="offline-chat">']:
            with self.assertRaises(ValueError):
                enhance(HOME + tag)
        with self.assertRaises(ValueError):
            enhance(HOME.replace("Z.", "Z!"))

    @patch.dict("os.environ", RETRO_ANSWERS_OFF="1")
    def test_off(self):
        self.assertEqual(enhance(HOME), HOME)
