"""Inspect available historical Fedora RPMs without installing or loading the plugins."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

root, output = map(Path,sys.argv[1:])
def header(data,offset):
    marker,_,count,size=struct.unpack_from(">4sIII",data,offset)
    if marker!=b"\x8e\xad\xe8\x01":
        raise ValueError("Invalid RPM header")
    start=offset+16+16*count
    end=start+size
    if end>len(data): raise ValueError("Truncated header")
    tags={}
    for i in range(count):
        tag,typ,pos,n=struct.unpack_from(">IIII",data,offset+16+16*i)
        if typ in (6,8,9):
            values=data[start+pos:end].split(b"\0",n)
            tags[tag]=[v.decode("utf-8","replace") for v in values[:n]]
    return tags,end

recipes=("muse_scibasic","muse_create_sky","muse_scipost","muse_exp_combine","libmuse.so.34.0.0")
hashes=("d370f1b45bc33d7f9fc2a71f9eb3679a8df941e4d919430a7b0b86da30837f19",
        "762ade0e1bac8343395db87c5a6dc3974c5d42f57a520e2f260d371a63b49633",
        "9cbb656de8063bdf4ca282dfc3b84437490bc1a960ef2a39ebbdfbee69292032",
        "0be3b568538c5e34e9f039c777e9c175ad0b1781bf13c96023254b5448bcf9db")
records=[]
for n,expected in enumerate(hashes,1):
    path=root/f"esopipe-muse-recipes-1.6-{n}.fc23.x86_64.rpm"
    data=path.read_bytes()
    if data[:4]!=bytes.fromhex("edabeedb") or sha256(data).hexdigest()!=expected:
        raise ValueError(f"RPM magic or digest differs: {path.name}")
    _,end=header(data,96)
    tags,_=header(data,(end+7)&~7)
    if tags[1001]!=["1.6"]:
        raise ValueError("Unexpected historical RPM version")
    listing=subprocess.check_output(["tar.exe","-tf",str(path)]).decode()
    plugins={}
    for name in recipes:
        candidates=[m for m in listing.splitlines() if m.endswith("/"+(name if name.startswith("lib") else f"{name}.so"))]
        if len(candidates)!=1:
            raise ValueError(f"Not a single recipe {name}")
        member,=candidates
        binary=subprocess.check_output(["tar.exe","-xOf",str(path),member])
        if binary[:5]!=b"\x7fELF\x02":
            raise ValueError("Invalid 64-bit ELF")
        strings=re.findall(rb"[\x20-\x7e]{3,}",binary)
        versions=sorted({s.decode() for s in strings if re.fullmatch(rb"(?:muse[/-])?1\.6(?:\.[0-9]+)?",s)})
        marked=sorted({s.decode() for s in strings if b"MUSE Instrument Pipeline v" in s})
        plugins[name]=dict(member=member,sha256=sha256(binary).hexdigest(),
                           linkedLibraries=sorted({s.decode() for s in strings if re.fullmatch(rb"lib[^ /]+\.so(?:\.\d+)*",s)}),
                           stringsNearRelease=versions,logFormats=marked)
    records.append(dict(package=path.name,sha256=expected,headerVersion=tags[1001][0],headerRelease=tags[1002][0],
                        sourceRpm=tags.get(1044,[None])[0],plugins=plugins))
report=dict(schema="BKL046_MUSE_FEDORA_HISTORICAL_RPM_STATIC_V1",packages=records,
            index="https://ftp.eso.org/pub/dfs/pipelines/repositories/stable/fedora/23/x86_64/esopipe-muse-recipes/",
            authenticatedHistoricalExecution=False,pluginsLoaded=False)
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")

