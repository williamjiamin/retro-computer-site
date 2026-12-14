from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from office_frame import ASSET, enhance
from validate_site import Page, sha256

HOME = '<head></head><main><h1>Retro Computer</h1><p class="lead">One room.</p></main>'


class FrameTests(unittest.TestCase):
    def test_text_only(self):
        with TemporaryDirectory() as tmp:
            self.assertNotIn("<img ", enhance(HOME, Path(tmp)))
        result = enhance(HOME)
        self.assertIn("One room.", result)
        self.assertIn("min-height:44px", result)
        self.assertIn(":focus-visible", result)
        self.assertIn("forced-colors", result)
        self.assertNotIn("url(", result)
        self.assertEqual(enhance(result), result)

    def test_wrong_asset(self):
        with TemporaryDirectory() as tmp:
            asset = Path(tmp) / ASSET
            asset.parent.mkdir()
            asset.write_bytes(b"not the reviewed capture")
            with self.assertRaises(ValueError):
                enhance(HOME, Path(tmp))

    def test_matching_hash_branch(self):
        # Exercise only HTML/URL wiring; this is not visual evidence.
        with TemporaryDirectory() as tmp:
            asset = Path(tmp) / ASSET
            asset.parent.mkdir()
            asset.write_bytes(b"test")
            with patch("office_frame.EXPECTED_SHA", sha256(asset)):
                result = enhance(HOME, Path(tmp))
            page = Page()
            page.feed(result)
            self.assertEqual(page.links, [("./" + ASSET, "resource"), ("./" + ASSET, "nav")])
            self.assertIn('width="2880" height="1800"', result)
            self.assertIn('alt="The Office:', result)
            self.assertEqual(page.heading_one_count, 1)

    def test_symlink(self):
        with TemporaryDirectory() as tmp:
            asset = Path(tmp) / ASSET
            asset.parent.mkdir()
            asset.symlink_to("absent")
            with self.assertRaises(ValueError):
                enhance(HOME, Path(tmp))

    def test_action_moves_once(self):
        for tag in ('<a href="https://apps.apple.com/app/id6809175361">Store</a>',
                    '<a href="#support" data-retro-route="availability">Ask</a>'):
            staged = enhance(HOME.replace('</main>', '<p>' + tag + '</p></main>'))
            self.assertEqual(staged.count(tag), 1)
            self.assertLess(staged.index(tag), staged.index('</header>'))

    def test_wrong_shape(self):
        for item in [HOME * 2, HOME.replace("lead", "other"), HOME.replace("</h1>", "</h1>x")]:
            with self.assertRaises(ValueError):
                enhance(item)

    @patch.dict("os.environ", RETRO_FRAME_OFF="1")
    def test_off(self):
        self.assertEqual(enhance(HOME), HOME)
