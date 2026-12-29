#!/usr/bin/env python3
"""Read-only compatibility inventory; findings are candidates, not automatic patches."""
import argparse,json,re
from collections import Counter
from pathlib import Path
RULES={
"android guard":r"\bUNITY_ANDROID\b",
"android java/JNI":r"\bAndroid(?:JavaClass|JavaObject|JNI)\b",
"legacy component property":r"\.(?:camera|renderer|rigidbody|collider|audio)\b",
"legacy screen resolution":r"\bScreen\.(?:resolutions|SetResolution)\b",
"desktop input polling":r"\bInput\.(?:GetKey\w*|GetButton\w*|GetAxis\w*)\s*\(",
"render texture dependency":r"\b(?:RenderTexture|targetTexture)\b",
"persistent data or streaming assets":r"\bApplication\.(?:persistentDataPath|streamingAssetsPath)\b"}
def audit(root):
    assets=root/"Assets";version=root/"ProjectSettings/ProjectVersion.txt"
    if not assets.is_dir() or not version.is_file():raise ValueError("Expected a reconstructed Unity project")
    version_text=version.read_text(errors="replace")
    records={k:[] for k in RULES};counts=Counter();plugins=[]
    for p in assets.rglob("*"):
        if p.is_symlink() or not p.is_file():continue
        suffix=p.suffix.lower();rel=p.relative_to(root).as_posix()
        if suffix in (".dll",".so",".dylib",".bundle",".aar",".jar"):
            plugins.append(rel)
        if suffix!=".cs":continue
        if p.stat().st_size>4*1024**2:continue
        source=p.read_text(errors="replace")
        for k,pattern in RULES.items():
            matches=list(re.finditer(pattern,source))
            if matches:
                counts[k]+=len(matches)
                if len(records[k])<20:records[k].append({"file":rel,"count":len(matches)})
    return {"project_version":version_text.splitlines(),"counts":dict(counts),"examples":records,
            "native_and_managed_plugin_candidates":plugins,
            "note":"Heuristic scan only: guard intent, scoped identifiers, shader materials, and runtime logs need review."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("project",type=Path);a=p.parse_args()
    try:print(json.dumps(audit(a.project),indent=2))
    except (ValueError,OSError) as e:raise SystemExit(str(e))
if __name__=="__main__":main()
