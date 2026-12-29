from __future__ import annotations
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import scan_compatibility as scanner
import analyze_build_log as logs


class CompatibilityTests(unittest.TestCase):
    def project(self, source):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "Assets").mkdir()
        (root / "ProjectSettings").mkdir()
        (root / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.0f1")
        (root / "Assets/Example.cs").write_text(source)
        return root

    def test_expression(self):
        self.assertTrue(scanner.evaluate("UNITY_IOS && !UNITY_EDITOR", {"UNITY_IOS"}))
        self.assertFalse(scanner.evaluate("UNITY_IOS && !UNITY_EDITOR", {"UNITY_IOS", "UNITY_EDITOR"}))
        self.assertTrue(scanner.evaluate("(A || B) && !C == true", {"B"}))
        with self.assertRaises(ValueError):
            scanner.evaluate("A + B", {"A"})

    def test_directive_else_and_elif(self):
        code = "#define FLAG\n#if UNITY_ANDROID\nandroid\n#elif FLAG\nflagged\n#else\nother\n#endif"
        self.assertEqual([x for x in scanner.preprocess(code, set()) if x], ["flagged"])
        self.assertEqual([x for x in scanner.preprocess(code, {"UNITY_ANDROID"}) if x], ["android"])
        with self.assertRaises(ValueError):
            scanner.preprocess("#if A\nfoo", set())

    def test_real_shape_editor_player_layout(self):
        root = self.project("""public class Controls
{
    public int sensitivity = 1;
#if UNITY_IOS && !UNITY_EDITOR
    public int touch = 1;
    public int autoHide = 1;
#else
    public int touch;
#endif
}""")
        found = scanner.scan(root)["findings"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["rule"], "serialization-layout")
        self.assertIn("autoHide", found[0]["detail"])
        self.assertIn("iOS player", found[0]["detail"])
        p = root / "Assets/Example.cs"
        p.write_text(p.read_text().replace("    public int autoHide = 1;\n", "").replace("#endif", "#endif\n    public int autoHide = 1;"))
        self.assertEqual(scanner.scan(root)["findings"], [])

    def test_identical_fields_with_different_defaults(self):
        root = self.project("""class Controls
{
#if UNITY_EDITOR
    public int mode = 0;
#else
    public int mode = 1;
#endif
}""")
        self.assertEqual(scanner.scan(root)["findings"], [])

    def test_nonserialized_fields_are_ignored(self):
        root = self.project("""class Controls
{
#if !UNITY_EDITOR
    public static int Cache;
    [System.NonSerialized]
    public int Scratch;
    private int hidden;
    [SerializeField]
    private int serialized;
#endif
}""")
        result = scanner.scan(root)["findings"]
        self.assertEqual(len(result), 1)
        self.assertIn("serialized", result[0]["detail"])

    def test_platform_guard_and_comment(self):
        root = self.project("""class X
{
    void InputTest()
    {
        // AndroidJavaObject is a comment
#if UNITY_ANDROID
        AndroidJavaObject j = null;
#endif
        var resolutions = Screen.resolutions;
    }
}""")
        self.assertEqual([f["rule"] for f in scanner.scan(root)["findings"]], ["desktop-resolution"])

    def test_editor_directory(self):
        root = self.project("class X {}")
        (root / "Assets/Editor").mkdir()
        (root / "Assets/Editor/Only.cs").write_text("AndroidJavaObject unused;")
        self.assertEqual(scanner.scan(root)["files_scanned"], 1)

    def test_custom_define(self):
        root = self.project("""class X
{
#if FEATURE && !UNITY_EDITOR
    public int extra;
#endif
}""")
        self.assertFalse(scanner.scan(root)["findings"])
        self.assertEqual(scanner.scan(root, {"FEATURE"})["findings"][0]["rule"], "serialization-layout")

    def test_independent_classes_not_collapsed(self):
        root = self.project("""class A
{
    public int common;
#if !UNITY_EDITOR
    public int mode;
#endif
}
class B
{
    public int common;
#if UNITY_EDITOR
    public int mode;
#endif
}""")
        d = [f["detail"] for f in scanner.scan(root)["findings"]]
        self.assertTrue(any("A.mode" in x and "iOS player" in x for x in d))
        self.assertTrue(any("B.mode" in x and "Editor" in x for x in d))


class LogTests(unittest.TestCase):
    def test_serialization_specific_beats_secondary(self):
        result = logs.analyze([
            "Type 'Controls' has an extra field 'auto_hide_touch' of type 'System.Int32' in the player",
            "Addressable content build failure",
            "Unity process exited with code 1.",
        ])
        self.assertEqual(result["primary"]["rule"], "serialized-layout")
        self.assertEqual(result["primary"]["first_line"], 1)

    def test_script_echo_not_runtime_error(self):
        result = logs.analyze(['\x1b[36;1mecho "::error::Unity process exited with code 1"\x1b[0m', "Done"])
        self.assertIsNone(result["primary"])

    def test_billing_not_compiler(self):
        self.assertEqual(logs.analyze(["The job was not started because recent account payments have failed"])["primary"]["rule"], "billing")

    def test_secrets_not_returned(self):
        secret = "https://example.invalid/?token=SECRET123"
        result = logs.analyze([secret + " error CS0246: missing", "error CS0246 again"])
        self.assertNotIn("SECRET123", json.dumps(result))
        self.assertEqual(result["primary"]["occurrences"], 2)

    def test_unknown_is_not_success(self):
        self.assertIsNone(logs.analyze(["job ended"])["primary"])

class DoctorTests(unittest.TestCase):
    def test_combined_report(self):
        import doctor
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "build.log"
            log.write_text("error CS0246: cannot find type")
            result = doctor.report(project=root, log=log)
            self.assertIn("project_inventory", result["review_required"])
            self.assertIn("compatibility", result["review_required"])
            self.assertIn("log", result["review_required"])
            self.assertEqual(result["results"]["log"]["primary"]["rule"], "compiler")


if __name__ == "__main__":
    unittest.main()
