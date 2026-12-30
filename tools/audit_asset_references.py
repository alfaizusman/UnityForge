#!/usr/bin/env python3
"""Read-only heuristic for broken Unity text-asset GUID and script references."""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re

GUID = re.compile(r"^guid:\s*([0-9a-f]{32})\s*$", re.I | re.M)
REF = re.compile(r"\{\s*fileID:\s*(-?\d+)\s*,\s*guid:\s*([0-9a-f]{32})\s*(?:,\s*type:\s*\d+\s*)?\}", re.I)
NO_SCRIPT = re.compile(r"^\s*m_Script:\s*\{\s*fileID:\s*0\s*\}\s*$")
# Built-ins and null GUIDs do not correspond to project .meta files.
BUILTIN = {"0" * 32, "0000000000000000d000000000000000", "0000000000000000e000000000000000", "0000000000000000f000000000000000"}
TEXT_EXT = {".unity", ".prefab", ".asset", ".mat", ".anim", ".controller", ".overridecontroller", ".playable", ".spriteatlas", ".rendertexture"}
MAX_BYTES = 16 * 1024 * 1024
MAX_FINDINGS = 5000

def walk(root):
    if not root.is_dir() or root.is_symlink():
        return
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(n for n in dirs if not (Path(directory)/n).is_symlink() and not n.startswith("."))
        for n in sorted(files):
            p = Path(directory)/n
            if p.is_file() and not p.is_symlink():
                yield p

def audit(project: Path, include_package_cache=False):
    project = project.resolve()
    if not (project/"Assets").is_dir():
        raise ValueError("expected a Unity project containing Assets/")
    roots = [project/"Assets", project/"Packages", project/"ProjectSettings"]
    if include_package_cache:
        roots.append(project/"Library"/"PackageCache")
    index = defaultdict(list)
    files = []
    skipped = 0
    for root in roots:
        for p in walk(root):
            if p.suffix.lower() == ".meta":
                if p.stat().st_size > MAX_BYTES:
                    skipped += 1
                    continue
                m = GUID.search(p.read_text(encoding="utf-8-sig", errors="replace"))
                if m:
                    index[m.group(1).lower()].append(p.relative_to(project).as_posix())
            elif p.suffix.lower() in TEXT_EXT:
                files.append(p)
    issues = []
    counts = defaultdict(int)
    def add(rule, path, line=None, guid=None, detail=None):
        counts[rule] += 1
        if len(issues) < MAX_FINDINGS:
            issues.append(dict(rule=rule, path=path, line=line, guid=guid, detail=detail))
    for guid, paths in sorted(index.items()):
        if len(paths) > 1:
            add("duplicate-guid", paths[0], guid=guid, detail=paths)
    scanned = references = 0
    for p in files:
        if p.stat().st_size > MAX_BYTES:
            skipped += 1
            continue
        data = p.read_bytes()
        if not data.lstrip(b"\xef\xbb\xbf \r\n").startswith(b"%YAML"):
            skipped += 1
            continue
        scanned += 1
        path = p.relative_to(project).as_posix()
        for line_no, line in enumerate(data.decode("utf-8-sig", errors="replace").splitlines(), 1):
            if NO_SCRIPT.match(line):
                add("null-script", path, line_no, detail="Explicit m_Script fileID: 0; inspect missing component.")
            for m in REF.finditer(line):
                fid, guid = int(m.group(1)), m.group(2).lower()
                if fid == 0 or guid in BUILTIN:
                    continue
                references += 1
                if guid not in index:
                    add("unresolved-guid", path, line_no, guid, "No matching scanned .meta; may belong to an unscanned package.")
    return {"guid_count": len(index), "text_assets_scanned": scanned, "references_scanned": references,
            "files_skipped": skipped, "counts": dict(counts), "findings": issues,
            "truncated": sum(counts.values()) > len(issues),
            "note": "Heuristic text-only check. External packages and binary assets may be unscanned; matching GUID does not prove fileID validity."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--include-package-cache", action="store_true", help="Also read existing Library/PackageCache .meta files and text assets")
    p.add_argument("--strict", action="store_true", help="Fail on duplicate GUID or explicit null script (not unresolved external references)")
    p.add_argument("--fail-unresolved", action="store_true", help="Also fail if any scanned reference cannot be resolved")
    a = p.parse_args()
    try:
        result = audit(a.project, a.include_package_cache)
    except (OSError, ValueError) as e:
        p.exit(2, f"error: {e}\n")
    print(json.dumps(result, indent=2))
    counts = result["counts"]
    return int(bool((a.strict and (counts.get("duplicate-guid") or counts.get("null-script"))) or (a.fail_unresolved and counts.get("unresolved-guid"))))

if __name__ == "__main__":
    raise SystemExit(main())
