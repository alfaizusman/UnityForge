import json
from pathlib import Path
import sys
import tempfile
import unittest
import importlib.util

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import audit_asset_references as refs
import check_workflow as workflow
import analyze_build_log as logs

GUID = "1234567890abcdef1234567890abcdef"
UNKNOWN = "a" * 32

class References(unittest.TestCase):
    def test_guid_reference_and_missing_script(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            assets = root/"Assets"
            assets.mkdir()
            (assets/"Example.cs.meta").write_text("fileFormatVersion: 2\nguid: "+GUID+"\n")
            (assets/"Object.prefab").write_text("%YAML 1.1\n--- !u!114 &1\n  m_Script: {fileID: 11500000, guid: "+GUID+", type: 3}\n  next: {fileID: 12, guid: "+UNKNOWN+", type: 3}\n  m_Script: {fileID: 0}\n")
            out = refs.audit(root)
            self.assertEqual(out["counts"], {"unresolved-guid": 1, "null-script": 1})
            self.assertEqual(out["references_scanned"], 2)
            self.assertEqual(out["findings"][0]["guid"], UNKNOWN)
    def test_duplicate_and_package_index(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"Assets").mkdir(); (root/"Packages").mkdir()
            for folder,name in [("Assets","one"),("Packages","two")]:
                (root/folder/(name+".meta")).write_text("guid: "+GUID+"\n")
            self.assertEqual(refs.audit(root)["counts"], {"duplicate-guid":1})
    def test_builtin_and_binary_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"Assets").mkdir()
            (root/"Assets/x.asset").write_bytes(b"binary")
            (root/"Assets/x.prefab").write_text("%YAML 1.1\n  mat: {fileID: 2, guid: 0000000000000000f000000000000000, type: 0}\n")
            report=refs.audit(root)
            self.assertFalse(report["findings"])
            self.assertEqual(report["files_skipped"],1)
    def test_not_project(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError): refs.audit(Path(td))

@unittest.skipUnless(importlib.util.find_spec("yaml"), "optional PyYAML not installed")
class Workflows(unittest.TestCase):
    def audit(self, body, **kwargs):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.yml"; p.write_text(body)
            return workflow.audit(p, **kwargs)
    def test_no_execution_and_syntax(self):
        with tempfile.TemporaryDirectory() as td:
            marker=Path(td)/"must-not-exist"
            result=self.audit(f"""jobs:
  demo:
    runs-on: ubuntu-latest
    steps:
      - run: |
          touch '{marker}'
          python3 - <<'PY'
          if True:
              print("ok")
          PY
""")
            self.assertFalse(marker.exists())
            self.assertFalse(result["errors"])
            self.assertEqual(result["python_checked"],1)
    def test_broken_heredoc_python(self):
        result=self.audit("""jobs:
  demo:
    runs-on: ubuntu-latest
    steps:
      - run: |
          python3 - <<'PY'
          if True:
          print("bad")
          PY
""")
        self.assertEqual(result["errors"][0]["rule"],"python-syntax")
    def test_bad_shell_and_duplicate_yaml(self):
        result=self.audit("jobs:\n  demo:\n    runs-on: ubuntu-latest\n    steps:\n      - run: if true; then\n")
        self.assertEqual(result["errors"][0]["rule"],"bash-syntax")
        with self.assertRaises(ValueError): self.audit("jobs: {}\njobs: {}\n")
    def test_dynamic_shell_requires_choice(self):
        text="jobs:\n  demo:\n    runs-on: ${{ inputs.runner }}\n    steps:\n      - run: echo hi\n"
        self.assertEqual(len(self.audit(text)["skipped"]),1)
        self.assertEqual(self.audit(text,assume_posix=True)["bash_checked"],1)

class NewLogPatterns(unittest.TestCase):
    def test_expired_link_and_scope(self):
        r=logs.analyze(["curl: (22) The requested URL returned error: 410", "Process completed with exit code 22."])
        self.assertEqual(r["primary"]["rule"],"input-download-gone")
        r=logs.analyze(["error CS0136: local name in enclosing scope","Addressable content build failure"])
        self.assertEqual(r["primary"]["rule"],"compiler-scope")
    def test_assetbundle_platform(self):
        self.assertEqual(logs.analyze(["AssetBundle was not built for this platform"])["primary"]["rule"],"assetbundle-platform")

if __name__=="__main__":
    unittest.main()
