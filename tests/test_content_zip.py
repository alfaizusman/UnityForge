import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import audit_content_zip as content


class ContentZipTests(unittest.TestCase):
    def make(self, files, **kwargs):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        path = Path(td.name)/"package.zip"
        with zipfile.ZipFile(path, "w", **kwargs) as z:
            for name, payload in files:
                z.writestr(name, payload)
        return path

    def rules(self, path, **kwargs):
        return {x["rule"] for x in content.audit(path, **kwargs)["errors"]}

    def test_candidates_and_crc(self):
        path = self.make([("mods/example", b"UnityFS\0synthetic"),
                          ("mod.json", b"{}"), ("Plugin.dll", b"synthetic"),
                          ("entry.lua", b"-- sample")], compression=zipfile.ZIP_DEFLATED)
        r = content.audit(path, verify_crc=True)
        self.assertFalse(r["errors"])
        self.assertTrue(r["crc_verified"])
        self.assertEqual(r["bundle_header_candidates"], ["mods/example"])
        self.assertEqual(r["manifest_candidates"], ["mod.json"])
        self.assertIn("Plugin.dll", r["code_or_plugin_candidates"])
        self.assertIn("assetbundle-target-not-certified", {x["rule"] for x in r["warnings"]})
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_traversal_and_absolute_paths(self):
        p = self.make([("../outside", b"x"), ("/absolute", b"x"),
                       ("C:/drive", b"x"), ("foo\\bar", b"x")])
        self.assertIn("unsafe-path", self.rules(p))

    def test_case_and_unicode_collisions(self):
        p = self.make([("A.json", b"x"), ("a.json", b"x"),
                       ("caf\u00e9", b"x"), ("cafe\u0301", b"x")])
        self.assertIn("duplicate-normalized-path", self.rules(p))

    def test_symlink(self):
        link = zipfile.ZipInfo("link")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assertIn("non-regular-entry", self.rules(self.make([(link, b"outside")])))

    def test_file_as_parent(self):
        self.assertIn("file-directory-conflict", self.rules(
            self.make([("a", b"x"), ("A/child", b"x")])))

    def test_limits(self):
        p = self.make([("a", b"a"*30), ("b", b"b"*30)])
        self.assertEqual(self.rules(p, max_member=20, max_total=50),
                         {"member-size-limit", "total-size-limit"})
        with self.assertRaises(ValueError):
            content.audit(p, max_entries=1)
        with self.assertRaises(ValueError):
            content.audit(p, max_archive=1)

    def test_crc_corruption(self):
        p = self.make([("file", b"abcde"*4000)])
        data = p.read_bytes()
        # Same-size data mutation outside the tiny header sample.
        pos = data.index(b"abcde"*100)+1000
        p.write_bytes(data[:pos]+bytes([data[pos]^1])+data[pos+1:])
        self.assertIn("member-read-or-crc-failed", self.rules(p, verify_crc=True))

    def test_empty_and_unsupported_compression(self):
        self.assertIn("empty-package", self.rules(self.make([])))
        p = self.make([("file", b"x")], compression=zipfile.ZIP_BZIP2)
        self.assertIn("unsupported-compression", self.rules(p))

    def test_cli_strict(self):
        p = self.make([("../outside", b"x")])
        r = subprocess.run([sys.executable, str(ROOT/"tools/audit_content_zip.py"),
                            str(p), "--strict"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("unsafe-path", json.loads(r.stdout)["errors"][0]["rule"])


if __name__ == "__main__":
    unittest.main()
