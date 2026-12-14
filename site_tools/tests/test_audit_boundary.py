from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_site import audit, safe_path, verify_downloads, sha256


class AuditBoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "index.html").write_text('<html lang="en"><meta name="viewport" content="x">'
                                             '<meta name="description" content="x"><h1>Test</h1></html>')

    def test_link_inside(self):
        link = self.root / "alias"
        link.symlink_to("index.html")
        with self.assertRaises(ValueError):
            safe_path(self.root, "alias")

    def test_linked_parent(self):
        (self.root / "indirect").symlink_to(".", target_is_directory=True)
        with self.assertRaises(ValueError):
            safe_path(self.root, "indirect/index.html")

    def test_audit_rejects_before_read(self):
        (self.root / "hidden.css").symlink_to("index.html")
        with patch.object(Path, "read_text", side_effect=AssertionError("read before check")):
            report = audit(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("symlink", report["errors"][0])

    def test_directory_and_broken_link(self):
        (self.root / "pending").symlink_to("gone")
        self.assertFalse(audit(self.root)["ok"])

    def test_encoded(self):
        for url in ["%2Fetc", "%5cnotes", "files/%00.txt", "%2e%2e/no", "a%0Ab"]:
            with self.assertRaises(ValueError):
                safe_path(self.root, url)
        self.assertEqual(safe_path(self.root, "./my%20file"), self.root / "my file")

    def test_normal_and_bad_url(self):
        self.assertTrue(audit(self.root)["ok"])
        with (self.root / "index.html").open("a") as h:
            h.write('<a href="http://[">Invalid</a>')
        self.assertFalse(audit(self.root)["ok"])

    def catalog(self):
        folder = self.root / "downloads"
        folder.mkdir(exist_ok=True)
        target = folder / "item.txt"
        target.write_bytes(b"ok")
        digest = sha256(target)
        meta = {"schema_version": 1, "product": {"name": "A", "tagline": "B", "summary": "C",
                "room_count": 1, "desktop_count": 1, "game_count": 0},
                "rooms": [{"id": "test", "era": "1", "name": "A", "summary": "C"}],
                "downloads": [{"id": "item", "path": "downloads/item.txt", "media_type": "text/plain",
                               "summary": "A", "label": "Label"}]}
        (self.root / "site-metadata.json").write_text(json.dumps(meta))
        (self.root / "site-metadata.schema.json").write_text('{"properties":{"schema_version":{"const":1}}}')
        cat = {"schema_version": 1, "license": "CC0-1.0", "files": [{"path": "downloads/item.txt",
               "sha256": digest, "media_type": "text/plain", "label": "Label", "size_bytes": 2}]}
        (folder / "catalog.json").write_text(json.dumps(cat))
        (folder / "SHA256SUMS.txt").write_text(digest + "  downloads/item.txt\n")
        (self.root / "showcase.html").write_text(digest)
        return meta

    def test_repeated_checksum(self):
        self.catalog()
        self.assertEqual(verify_downloads(self.root), ([], 1))
        sums = self.root / "downloads/SHA256SUMS.txt"
        sums.write_text(sums.read_text() * 2)
        self.assertTrue(verify_downloads(self.root)[0])

    def test_malformed_documents(self):
        meta = self.catalog()
        for bad in [None, [], {**meta, "downloads": None}, {**meta, "downloads": [{"path": "downloads/item.txt"}]}]:
            (self.root / "site-metadata.json").write_text(json.dumps(bad))
            self.assertTrue(verify_downloads(self.root)[0])
        self.catalog()
        for bad in [{"properties": []}, {"properties": {"schema_version": None}},
                    {"properties": {"schema_version": {"const": True}}}]:
            (self.root / "site-metadata.schema.json").write_text(json.dumps(bad))
            self.assertTrue(verify_downloads(self.root)[0])
