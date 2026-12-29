import pathlib,plistlib,struct,tempfile,unittest,zipfile
from tools.inspect_unity_build import classify
from tools.inspect_ipa import inspect,macho_arch
from tools.audit_unity_project import audit
from tools.package_ipa import package
from tools.inspect_serialized_file import inspect as inspect_serialized

class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_il2cpp_folder_and_zip(self):
        data={"Game/GameAssembly.dll":b"MZfixture","Game/Game.exe":b"MZfixture","Game/UnityPlayer.dll":b"MZfixture",
            "Game/Game_Data/il2cpp_data/Metadata/global-metadata.dat":bytes.fromhex("af1bb1fa")+b"metadata",
            "Game/Game_Data/globalgamemanagers.assets":bytes(8)+struct.pack(">I",22)+bytes(36)+b"2023.2.22f1\0"+bytes(32)}
        for n,b in data.items():
            p=self.root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        a=classify(self.root)[0];self.assertIn("IL2CPP",a["backend"]);self.assertEqual(a["unity_version_hint"],"2023.2.22f1")
        z=self.root/"test.zip"
        with zipfile.ZipFile(z,"w") as f:
            for n,b in data.items():f.writestr(n,b)
        self.assertEqual(a,classify(z)[0])
    def test_mono(self):
        p=self.root/"Game_Data/Managed/Assembly-CSharp.dll";p.parent.mkdir(parents=True);p.write_bytes(b"MZ")
        self.assertEqual(classify(self.root)[0]["backend"],"Mono candidate")
    def test_incomplete(self):
        p=self.root/"Game_Data/il2cpp_data/Metadata/global-metadata.dat";p.parent.mkdir(parents=True);p.write_bytes(bytes.fromhex("af1bb1fa"))
        self.assertEqual(classify(self.root)[0]["backend"],"IL2CPP candidate")
        self.assertTrue(classify(self.root)[0]["notes"])
    def test_unsafe_zip(self):
        z=self.root/"bad.zip"
        with zipfile.ZipFile(z,"w") as f:f.writestr("../secret",b"x")
        with self.assertRaises(ValueError):classify(z)
    def test_ipa(self):
        z=self.root/"test.ipa";app="Payload/Game.app/"
        with zipfile.ZipFile(z,"w") as f:
            f.writestr(app+"Info.plist",plistlib.dumps({"CFBundleExecutable":"Game","CFBundleIdentifier":"example.game"}))
            f.writestr(app+"Game",struct.pack("<II",0xfeedfacf,0x100000c))
            f.writestr(app+"Data/test",b"x")
        result=inspect(z);self.assertEqual(result["architecture"],"arm64");self.assertTrue(result["has_game_data"])
    def test_wrong_ipa(self):
        z=self.root/"bad.ipa"
        with zipfile.ZipFile(z,"w") as f:f.writestr("Payload/../bad",b"x")
        with self.assertRaises(ValueError):inspect(z)
    def test_fat_arch(self):
        h=bytes.fromhex("cafebabe")+struct.pack(">6I",1,0x100000c,0,0,0,0)
        self.assertEqual(macho_arch(h),"fat (arm64 present)")
    def test_project_audit(self):
        (self.root/"Assets").mkdir();(self.root/"ProjectSettings").mkdir()
        (self.root/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2023.2.22f1")
        (self.root/"Assets/test.cs").write_text("#if UNITY_ANDROID\nInput.GetKeyDown(x);\n#endif")
        result=audit(self.root);self.assertEqual(result["counts"]["android guard"],1)
    def test_package(self):
        app=self.root/"Example.app";app.mkdir()
        (app/"Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable":"Example","CFBundleIdentifier":"example.test"}))
        (app/"Example").write_bytes(struct.pack("<II",0xfeedfacf,0x100000c))
        out=self.root/"Example.ipa"
        self.assertEqual(package(app,out)["architecture"],"arm64")
        with self.assertRaises(ValueError):package(app,out)
    def test_package_symlink_escape(self):
        app=self.root/"Example.app";app.mkdir()
        (app/"Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable":"Example"}))
        (app/"Example").write_bytes(struct.pack("<II",0xfeedfacf,0x100000c))
        (app/"bad").symlink_to(self.root/"private")
        out=self.root/"Example.ipa"
        with self.assertRaises(ValueError):package(app,out)
        self.assertFalse(out.exists())
    def test_serialized_metadata(self):
        meta=bytearray(b"2023.2.22f1\0"+struct.pack("<iBi",9,0,1))
        meta.extend(struct.pack("<iBh",1,0,-1)+bytes(16))
        meta.extend(struct.pack("<i",1));meta.extend(bytes((-(48+len(meta)))%4))
        meta.extend(struct.pack("<qqIi",1,0,32,0))
        off=48+len(meta);total=off+64
        p=self.root/"fake.assets";p.write_bytes(struct.pack(">4I",0,0,22,0)+bytes(4)+struct.pack(">IQQQ",len(meta),total,off,0)+meta+bytes(64))
        self.assertEqual(inspect_serialized(p)["object_count"],1)
        self.assertEqual(inspect_serialized(p,True)["objects"][1][:2],[1,32])
if __name__=="__main__":unittest.main()
