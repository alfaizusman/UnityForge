#!/usr/bin/env python3
"""Read-only inventory for a locally supplied Windows Unity build ZIP or folder."""
import argparse,json,stat,struct,zipfile
from pathlib import Path,PurePosixPath

MAX_ENTRIES=100000
def clean_name(name):
    p=name.replace(chr(92),"/").rstrip("/")
    parts=p.split("/")
    if p.startswith("/") or any(x in ("",".","..") or ":" in x or any(ord(c)<32 for c in x) for x in parts):
        raise ValueError("Unsafe input path")
    if any(x=="__MACOSX" or x.startswith("._") or x==".DS_Store" for x in parts):
        return None
    return p
class Folder:
    def __init__(self,path):
        self.path=path; self.names=[]
        if path.is_symlink(): raise ValueError("Input folder is a symlink")
        for p in path.rglob("*"):
            if p.is_symlink(): raise ValueError("Unexpected symlink in input")
            if not p.is_file(): continue
            n=clean_name(p.relative_to(path).as_posix())
            if n:self.names.append(n)
            if len(self.names)>MAX_ENTRIES:raise ValueError("Too many files")
    def prefix(self,name,n):
        with (self.path/name).open("rb") as f:return f.read(n)
    def size(self,n):return (self.path/n).stat().st_size
    def close(self):pass
class Archive:
    def __init__(self,path):
        self.z=zipfile.ZipFile(path);self.entries={}
        if len(self.z.infolist())>MAX_ENTRIES:raise ValueError("Too many ZIP entries")
        seen=set()
        for i in self.z.infolist():
            n=clean_name(i.filename)
            if not n or i.is_dir() or i.filename.endswith(chr(92)):continue
            if stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG) or i.flag_bits&1:
                raise ValueError("Unsupported ZIP entry")
            if n.casefold() in seen:raise ValueError("Duplicate case-insensitive ZIP path")
            seen.add(n.casefold());self.entries[n]=i
        self.names=list(self.entries)
    def prefix(self,name,n):
        with self.z.open(self.entries[name]) as f:return f.read(n)
    def size(self,n):return self.entries[n].file_size
    def close(self):self.z.close()

def classify(path):
    source=Folder(path) if path.is_dir() else Archive(path)
    try:
        groups={}
        for name in source.names:
            parts=PurePosixPath(name).parts
            for j,part in enumerate(parts[:-1]):
                if part.lower().endswith("_data"):
                    root="/".join(parts[:j]);data="/".join(parts[:j+1]);groups[(root,data)]=True;break
        if not groups:raise ValueError("No Unity-style *_Data directory found")
        reports=[]
        for root,data in sorted(groups):
            under={n[len(data)+1:]:n for n in source.names if n.startswith(data+"/")}
            top={n[len(root)+1:] if root else n:n for n in source.names if (n.startswith(root+"/") if root else True)}
            top={k.casefold():v for k,v in top.items() if "/" not in k}
            il2cpp=under.get("il2cpp_data/Metadata/global-metadata.dat")
            managed=[k for k in under if k.startswith("Managed/") and k.endswith(".dll")]
            game_assembly=top.get("gameassembly.dll")
            exe=next((v for k,v in top.items() if k==PurePosixPath(data).name[:-5].lower()+".exe"),None)
            backend="unknown"
            notes=[]
            if il2cpp or game_assembly:
                backend="IL2CPP candidate"
                if il2cpp and game_assembly and source.prefix(il2cpp,4)==bytes.fromhex("af1bb1fa") and source.prefix(game_assembly,2)==b"MZ":
                    backend="IL2CPP (metadata and PE header present)"
                else:notes.append("Incomplete or invalid IL2CPP input")
            elif managed:
                backend="Mono candidate"
            else:notes.append("No recognized managed assembly or IL2CPP metadata")
            header_name=under.get("globalgamemanagers.assets") or under.get("globalgamemanagers")
            version=None
            if header_name and source.size(header_name)>=48:
                # Unity serialized header includes a NUL-terminated version after
                # the extended v22 header or 20-byte v9–21 header.
                h=source.prefix(header_name,128)
                v=struct.unpack_from(">I",h,8)[0]
                o=48 if v>=22 else 20 if v>=9 else None
                if o and len(h)>o:
                    candidate=h[o:].split(b"\0",1)[0].decode("ascii","ignore")
                    if candidate and candidate[0].isdigit() and "." in candidate:version=candidate
            reports.append({"root":root or ".","data":data,"backend":backend,"unity_version_hint":version,
                "data_file_count":len(under),"data_bytes":sum(source.size(n) for n in under.values()),
                "game_assembly":bool(game_assembly),"game_executable":bool(exe),"unity_player":bool(top.get("unityplayer.dll")),
                "managed_dll_count":len(managed),"notes":notes})
        return reports
    finally:source.close()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:print(json.dumps({"builds":classify(a.input)},indent=2))
    except (ValueError,OSError,zipfile.BadZipFile) as e:raise SystemExit(str(e))
if __name__=="__main__":main()
