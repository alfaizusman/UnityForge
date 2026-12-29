#!/usr/bin/env python3
"""Inspect Unity v22 serialized metadata without extracting object payloads."""
import argparse,json,struct
from collections import Counter
from pathlib import Path
MAX_META=16*1024*1024

def metadata_length(hdr,expected_size):
    if len(hdr)<48:raise ValueError("short Unity header")
    v=struct.unpack_from(">I",hdr,8)[0]
    metadata,size,data_offset,_unknown=struct.unpack_from(">IQQQ",hdr,20)
    if v!=22 or hdr[16] not in (0,1) or size!=expected_size or not 0<metadata<MAX_META or not 48+metadata<=data_offset<=size:
        raise ValueError("unexpected Unity v22 file layout")
    # Exclude alignment padding and all object bodies.
    return 48+metadata

class Cursor:
    def __init__(self,b,offset=48):
        self.b=b;self.p=offset;self.e=">" if b[16] else "<"
    def read(self,n):
        if n<0 or self.p+n>len(self.b):raise ValueError("metadata cursor out of bounds")
        v=self.b[self.p:self.p+n];self.p+=n;return v
    def field(self,fmt):return struct.unpack(self.e+fmt,self.read(struct.calcsize(self.e+fmt)))[0]
    def string(self):
        end=self.b.find(b"\0",self.p)
        if end<0 or end-self.p>4096:raise ValueError("invalid metadata string")
        return self.read(end-self.p+1)[:-1].decode("utf-8",errors="strict")
    def count(self,limit):
        n=self.field("i")
        if not 0<=n<=limit:raise ValueError("metadata count outside limit")
        return n

def parse(b,expected_size):
    if len(b)!=metadata_length(b,expected_size):raise ValueError("unexpected metadata length")
    c=Cursor(b);unity=c.string();platform=c.field("i");trees=c.field("B")
    if trees not in (0,1):raise ValueError("unexpected type-tree flag")
    types=[]
    for _ in range(c.count(50000)):
        cid=c.field("i");strip=c.field("B");script=c.field("h")
        if cid==114:script_hash=c.read(16).hex()
        else:script_hash=None
        old_hash=c.read(16).hex()
        if trees:
            nodes=c.count(1000000);strings=c.count(MAX_META)
            c.read(nodes*32+strings)
            c.read(c.count(100000)*4)
        types.append((cid,script,script_hash,old_hash))
    objs={};class_counts=Counter()
    data_offset=struct.unpack_from(">Q",b,32)[0]
    for _ in range(c.count(1000000)):
        c.read((-c.p)%4)
        pid=c.field("q");offset=c.field("q");size=c.field("I");tid=c.field("i")
        if pid in objs or not 0<=tid<len(types) or offset<0 or data_offset+offset+size>expected_size:
            raise ValueError("invalid object table")
        cid,script,script_hash,old_hash=types[tid]
        class_counts[cid]+=1
        objs[pid]=[cid,size,script_hash,old_hash]
    return {"unity_version":unity,"platform":platform,"type_tree":bool(trees),
            "metadata_bytes":len(b),"file_size":expected_size,
            "types":len(types),"object_count":len(objs),
            "class_counts":dict(class_counts),"objects":objs}


def inspect(path,include_objects=False):
    with path.open("rb") as f:
        header=f.read(48)
        length=metadata_length(header,path.stat().st_size)
        metadata=header+f.read(length-48)
    report=parse(metadata,path.stat().st_size)
    if not include_objects:report.pop("objects")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("asset",type=Path)
    p.add_argument("--objects",action="store_true",help="include path IDs, class IDs, byte sizes, type hashes")
    a=p.parse_args()
    try:print(json.dumps(inspect(a.asset,a.objects),indent=2))
    except (ValueError,OSError,struct.error) as e:raise SystemExit(str(e))
if __name__=="__main__":main()
