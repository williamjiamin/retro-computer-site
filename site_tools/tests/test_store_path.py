from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store_path import TARGET, ORIGINAL, FALLBACK, enhance

EXTRA = '<a href="https://apps.apple.com/app/id123">Other app</a>'
HOME = '<main>' + ORIGINAL + '<h2 id="support">Support</h2>' + EXTRA + '</main>'


@patch.dict("os.environ", RETRO_STORE_CONFIRMED="0", RETRO_ROUTE_OFF="0")
class RouteTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(enhance(HOME), HOME.replace(ORIGINAL, FALLBACK))
        self.assertNotIn(TARGET, enhance(HOME))
        self.assertIn(EXTRA, enhance(HOME))

    def test_reapply(self):
        self.assertEqual(enhance(enhance(HOME)), enhance(HOME))

    def test_confirmation_is_exact(self):
        for v in ("", "yes", "0", "1 ", "true"):
            with patch.dict("os.environ", RETRO_STORE_CONFIRMED=v):
                self.assertIn(FALLBACK, enhance(HOME))

    def test_restore(self):
        staged = enhance(HOME)
        with patch.dict("os.environ", RETRO_STORE_CONFIRMED="1"):
            self.assertEqual(enhance(HOME), HOME)
            self.assertEqual(enhance(staged), HOME)

    def test_drift(self):
        for h in [HOME.replace("support", "other"), HOME.replace(TARGET, "elsewhere"),
                  HOME + ORIGINAL, HOME + FALLBACK, HOME + TARGET, HOME + '<h2 id="support">']:
            with self.assertRaises(ValueError):
                enhance(h)

    def test_off(self):
        with patch.dict("os.environ", RETRO_ROUTE_OFF="1"):
            self.assertEqual(enhance(HOME), HOME)
