"""Check the direct metadata of attestation candidates without treating model names as serials."""
from collections import Counter
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import json
import re
import stat
import struct
import sys
import xml.etree.ElementTree as ET

root, work, material_root = map(Path, sys.argv[1:])
live_root = Path("F:/Astrofotografia")
contract_prefix = PureWindowsPath("K:/DigitalStarGate/BKL051/work")


def pinned(path, wanted):
    data = path.read_bytes()
    if sha256(data).hexdigest() != wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return data


inventory_pin="a7ca7902e32949466beb7ae465304ee9d38d2ade29247858491dd92dc3eb0f7e"
material_pin="c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120"
late_pin="e15b4d1172ab3b539df3cfbbf0ea9acfefe8b61fa1f0f3d49f2986e009b56fa8"
index=pinned(work/"dark695-fd-search-20261023-r1"/"dark-header-rows.jsonl",inventory_pin)
late=json.loads(pinned(work/"BKL051-F06-ripetizione-stagionale-M51-20261204"/"riscontro.json",late_pin))
material=json.loads(pinned(material_root/"material.json",material_pin))
entry=material["calibrationContract"]
contract_raw=pinned(Path(entry["path"]),entry["sha256"])
if len(contract_raw)!=entry["byteLength"]:
    raise ValueError("Unexpected contract length")
contract=json.loads(contract_raw)
refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}

camera={"INSTRUME":"695A-M","IMAGETYP":"DARK","GAIN":"15","OFFSET":"132","XBINNING":"1",
        "YBINNING":"1","SET-TEMP":"-10.0"}
dark_rows=[]
for raw in index.splitlines():
    row=json.loads(raw)
    if all(row["keywords"].get(k)==[v] for k,v in camera.items()):
        dark_rows.append(row)
if len(dark_rows)!=20:
    raise ValueError("Dark selection changed")

ns="{http://www.pixinsight.com/xisf}"
serial_field=re.compile(r"serial|camsn|camera.*(?:uid|idnumber)|device.*(?:uid|serial|identifier)|sensor.*id",re.I)
monitor_field=re.compile(r"illumina|photodiode|radiom|luxmeter|photometer|flatsource|flatpanel|clockuncert|exposuresettl",re.I)
device_field=re.compile(r"instrument|camera|detector|driver|sensor|firmware|acquisition",re.I)
count=Counter()
presence=Counter()
group_features={}
observed_paths=[]


def check_header(path, area, expected, header_pin=None, full_pin=None):
    if path.suffix.casefold()!=".xisf" or not path.is_relative_to(area) or path.resolve(strict=True)!=area.resolve(strict=True)/path.relative_to(area):
        raise ValueError("Candidate escaped known storage scope")
    st=path.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_size!=expected:
        raise ValueError("Candidate object or length differs")
    with path.open("rb") as f:
        lead=f.read(16)
        n,reserved=struct.unpack_from("<II",lead,8)
        if lead[:8]!=b"XISF0100" or reserved or not 1<=n<=2_000_000 or n+16>expected:
            raise ValueError("Unexpected XISF header")
        head=lead+f.read(n)
        if len(head)!=n+16:
            raise ValueError("Short XISF header")
        if header_pin and sha256(head).hexdigest()!=header_pin:
            raise ValueError("Indexed header digest differs")
        if full_pin:
            digest=sha256(head)
            while chunk:=f.read(262144):
                digest.update(chunk)
            if digest.hexdigest()!=full_pin:
                raise ValueError("Contract payload digest differs")
    after=path.stat()
    if (st.st_size,st.st_mtime_ns,st.st_ino,st.st_dev)!=(after.st_size,after.st_mtime_ns,after.st_ino,after.st_dev):
        raise ValueError("Candidate changed during reading")
    xml=ET.fromstring(head[16:])
    images=xml.findall(ns+"Image")
    if len(images)!=1 or images[0].get("geometry")!="2752:2160:1":
        raise ValueError("Candidate image geometry differs")
    namevalues=[(node.get(key,""),node.get("value",node.text or ""))
                for tag,key in (("Property","id"),("FITSKeyword","name"))
                for node in xml.iter(ns+tag)]
    if not any(k in ("INSTRUME","Instrument:Camera:Name") and "695A-M" in v for k,v in namevalues):
        raise ValueError("Expected camera model missing")
    return sha256(head).hexdigest(), namevalues


def add(group, ref, path, area, size, header_pin=None, full_pin=None):
    digest, kv=check_header(path,area,size,header_pin,full_pin)
    keys={k for k,_ in kv}
    serial=sorted(k for k in keys if serial_field.search(k))
    monitor=sorted(k for k in keys if monitor_field.search(k))
    control=sorted(k for k in keys if device_field.search(k) or k in ("CREATOR","INSTRUME","SWCREATE"))
    count[group]+=1
    presence["serialCandidateHeaders"]+=bool(serial)
    presence["monitorCandidateHeaders"]+=bool(monitor)
    presence["cameraModelHeaders"]+=1
    group_features.setdefault(group,[]).append(dict(ref=ref,headerSha256=digest,serialFieldNames=serial,
        monitorFieldNames=monitor,deviceOrCaptureFieldNames=control))
    observed_paths.append((group,path))


for n,row in enumerate(sorted(dark_rows,key=lambda r:r["headerSha256"]),start=1):
    stamp=row["keywords"]["DATE-OBS"][0]
    if not stamp.startswith("2026-09-16"):
        raise ValueError("Same-day dark date changed")
    add("septemberDark",f"D{n:02}",Path(row["path"]),live_root,row["bytes"],header_pin=row["headerSha256"])
for label, selected in (("septemberFlat", sorted(late["lateFiles"])),
                        ("octoberFirstFrameProfile",["CAL-074","CAL-075"])):
    for key in selected:
        row=refs[key]
        path=work.joinpath(*PureWindowsPath(row["path"]).relative_to(contract_prefix).parts)
        add(label,key,path,work,row["byteLength"],full_pin=row["sha256"])

# Scope discovery only. File names and content of arbitrary sidecars stay undisclosed.
sidecars={}
side_extensions={".log",".etl",".evtx",".csv",".nina",".sequence",".json",".txt",".xml",".xmp"}
for group in sorted(count):
    roots={path.parent for name,path in observed_paths if name==group}
    categories=Counter()
    for folder in roots:
        for path in folder.iterdir():
            if path.suffix.casefold() in side_extensions and path.is_file() and not path.is_symlink():
                categories[path.suffix.casefold()]+=1
    sidecars[group]=dict(parentFolders=len(roots),candidateSuffixCounts=dict(sorted(categories.items())))
report=dict(
    schema="BKL051_F06_ORIGINAL_ACQUISITION_METADATA_SCOPE_V1",
    sourcePins=dict(darkHeaderIndex=inventory_pin,scienceMaterial=material_pin,
                    calibrationContract=entry["sha256"],septemberFlatReport=late_pin),
    groups=dict(count),cameraModelHeaders=presence["cameraModelHeaders"],
    serialCandidateHeaders=presence["serialCandidateHeaders"],monitorCandidateHeaders=presence["monitorCandidateHeaders"],
    adjacentSidecarInventory=sidecars,headers=group_features,
    physicalCameraSerialAttested=False,controlledIlluminationMonitorAttested=False,
    nativeAdmissionRequested=False,PixInsightStarted=False
)
with (root/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
print(json.dumps({key:value for key,value in report.items() if key!="headers"}))