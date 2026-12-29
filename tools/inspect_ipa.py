#!/usr/bin/env python3
"""Read-only checks for a locally supplied unsigned/signed IPA."""
import argparse,json,plistlib,struct,zipfile
from pathlib import Path,PurePosixPath

ARM64=0x0100000c
def macho_arch(header):
    if len(header)<8:return "unknown"
    magic,cpu=struct.unpack("<II",header[:8])
    if magic==0xfeedfacf and cpu==ARM64:return "arm64"
    if magic==0xfeedfacf:return f"mach-o cpu 0x{cpu:x}"
    if header[:4] in (bytes.fromhex("cafebabe"),bytes.fromhex("cafebabf")):
        n=struct.unpack_from(">I",header,4)[0]; stride=20 if header[:4]==bytes.fromhex("cafebabe") else 32
        if n>64 or len(header)<8+n*stride:return "fat (header truncated)"
        archs=[struct.unpack_from(">I",header,8+i*stride)[0] for i in range(n)]
        return "fat (arm64 present)" if ARM64 in archs else "fat (without arm64)"
    return "not a recognized Mach-O"
def inspect(path,crc=True):
    with zipfile.ZipFile(path) as z:
        if crc and z.testzip() is not None:raise ValueError("IPA CRC check failed")
        names=z.namelist()
        if len(set(n.casefold() for n in names))!=len(names):raise ValueError("Duplicate IPA entries")
        for n in names:
            p=PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or chr(92) in n or ":" in n or not p.parts or p.parts[0]!="Payload":
                raise ValueError("Unexpected IPA path")
        plists=[n for n in names if n.endswith(".app/Info.plist") and len(PurePosixPath(n).parts)==3]
        if len(plists)!=1:raise ValueError("Expected exactly one Payload app")
        root=plists[0].rsplit("/",1)[0];info=plistlib.loads(z.read(plists[0]))
        exe=info.get("CFBundleExecutable")
        if not isinstance(exe,str) or not exe or "/" in exe or exe not in [PurePosixPath(n).name for n in names]:
            raise ValueError("Invalid executable name")
        def arch(name):
            with z.open(name) as f:return macho_arch(f.read(4096))
        binary=arch(root+"/"+exe)
        framework=root+"/Frameworks/UnityFramework.framework/UnityFramework"
        return {"app":root,"bundle_id":info.get("CFBundleIdentifier"),"version":info.get("CFBundleShortVersionString"),
            "minimum_ios":info.get("MinimumOSVersion"),"architecture":binary,
            "unity_framework_arch":arch(framework) if framework in names else None,
            "has_game_data":any(n.startswith(root+"/Data/") and not n.endswith("/") for n in names),
            "crc_checked":crc,"compressed_bytes":path.stat().st_size,
            "uncompressed_bytes":sum(i.file_size for i in z.infolist()),
            "warning":"Archive/architecture inspection does not verify code signatures, licensing, or gameplay."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("ipa",type=Path);p.add_argument("--skip-crc",action="store_true");a=p.parse_args()
    try:print(json.dumps(inspect(a.ipa,not a.skip_crc),indent=2))
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:raise SystemExit(str(e))
if __name__=="__main__":main()
