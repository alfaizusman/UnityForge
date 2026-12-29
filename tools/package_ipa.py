#!/usr/bin/env python3
"""Package a previously compiled local iOS app without changing its signatures."""
import argparse,os,plistlib,stat,zipfile
from pathlib import Path
try:
    from .inspect_ipa import inspect
except ImportError:
    from inspect_ipa import inspect

def package(app,out):
    if app.suffix!=".app" or not app.is_dir() or app.is_symlink():
        raise ValueError("Input must be a real .app directory")
    info=plistlib.loads((app/"Info.plist").read_bytes())
    exe=info.get("CFBundleExecutable")
    if not isinstance(exe,str) or not exe or "/" in exe or chr(92) in exe or not (app/exe).is_file():
        raise ValueError("App executable missing or invalid")
    if out.suffix!=".ipa" or out.exists() or out.is_symlink():raise ValueError("Output must be a new .ipa file")
    app=app.resolve();out=out.resolve()
    if out.is_relative_to(app):raise ValueError("Output cannot be inside app")
    out.parent.mkdir(parents=True,exist_ok=True)
    created=False
    try:
        with out.open("xb") as stream:
            created=True
            with zipfile.ZipFile(stream,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
                for p in sorted(app.rglob("*")):
                    n="Payload/"+app.name+"/"+p.relative_to(app).as_posix()
                    if p.is_symlink():
                        link=os.readlink(p)
                        if Path(link).is_absolute() or not p.resolve().is_relative_to(app):
                            raise ValueError("App symlink escapes bundle")
                        entry=zipfile.ZipInfo(n);entry.create_system=3
                        entry.external_attr=(stat.S_IFLNK|0o777)<<16
                        z.writestr(entry,os.fsencode(link))
                    elif p.is_dir():
                        z.write(p,n+"/")
                    elif p.is_file():z.write(p,n)
                    else:raise ValueError("Unsupported special file in app")
        report=inspect(out)
        if report["architecture"] not in ("arm64","fat (arm64 present)"):
            raise ValueError("Packaged executable is not ARM64")
        return report
    except Exception:
        if created:out.unlink(missing_ok=True)
        raise
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("app",type=Path);p.add_argument("ipa",type=Path);a=p.parse_args()
    try:
        result=package(a.app,a.ipa)
        print("IPA archive verified:",result["bundle_id"],result["architecture"])
        print("Signing and real-device behavior must be checked separately.")
    except (ValueError,OSError,zipfile.BadZipFile) as e:raise SystemExit(str(e))
if __name__=="__main__":main()
