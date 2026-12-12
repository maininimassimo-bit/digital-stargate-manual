"""Cross-check the controlled timing series against the pinned XISF reader."""
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys

BASE=Path(__file__).parent.parent
INTAKE=BASE/"BKL051-F06-telemetria-protocollo-20261204/verifica.py"
READER=BASE/"archive-suitability-20261023-r1/header_reader.py"
HEADER_PIN="7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869"
INTAKE_PIN="b2a69d769953746503a5002563b28552ff8ee04950d4bbac19529082ec366223"
PIN=re.compile("[a-f0-9]{64}")
PIXELS=2752*2160*2
EXACT={"INSTRUME":"695A-M","XBINNING":"1","YBINNING":"1","GAIN":"15","OFFSET":"132","IMAGETYP":"DARK"}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def module(path,pin):
    content=path.read_bytes()
    need(digest(content)==pin,"HEADER_BRIDGE_MODULE_PIN")
    space={"__file__":str(path),"__name__":"f06_header_bridge_dependency"}
    exec(compile(content,str(path),"exec"),space)
    return space


def one(keywords,name):
    values=keywords.get(name,[])
    need(len(values)==1,"HEADER_BRIDGE_KEYWORD:"+name)
    return values[0]


def stamp(keywords):
    system=keywords.get("TIMESYS",["UTC"])
    need(system==["UTC"],"HEADER_BRIDGE_TIME_SCALE")
    raw=one(keywords,"DATE-OBS")
    need("T" in raw,"HEADER_BRIDGE_TIME_VALUE")
    dt=datetime.fromisoformat(raw.replace("Z","+00:00"))
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def signature(info):
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_file_attributes,info.st_nlink)


def crosscheck(root,frame,clock,tolerance,reader):
    file=root/frame["name"]
    before=file.lstat()
    need(file.resolve(strict=True)==file and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
         not before.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "HEADER_BRIDGE_ORIGINAL_SCOPE")
    read=reader(dict(path=str(file),bytes=before.st_size,mtimeNS=before.st_mtime_ns,fileID=before.st_ino))
    need(read["format"]=="XISF" and len(read["images"])==1,"HEADER_BRIDGE_XISF")
    need(isinstance(frame["headerSha256"],str) and PIN.fullmatch(frame["headerSha256"]) and
         read["headerSha256"]==frame["headerSha256"],"HEADER_BRIDGE_HEADER_PIN")
    kw,layout=read["keywords"],read["images"][0]
    need(all(one(kw,k)==v for k,v in EXACT.items()) and Decimal(one(kw,"SET-TEMP"))==Decimal("-10"),
         "HEADER_BRIDGE_SETTINGS")
    need(Decimal(one(kw,"EXPTIME"))*1000==Decimal(frame["exposureMs"]),"HEADER_BRIDGE_EXPOSURE")
    need(layout.get("geometry")=="2752:2160:1" and layout.get("sampleFormat")=="UInt16" and
         layout.get("imageType")=="DARK" and layout.get("byteOrder","little")=="little" and
         "compression" not in layout,"HEADER_BRIDGE_LAYOUT")
    location=layout.get("location","").split(":")
    need(len(location)==3 and location[0]=="attachment" and all(x.isascii() and x.isdecimal() for x in location[1:]),
         "HEADER_BRIDGE_ATTACHMENT")
    offset,count=map(int,location[1:])
    need(read["headerBytesRead"]<=offset and count==PIXELS and offset+count==before.st_size,
         "HEADER_BRIDGE_ATTACHMENT")
    reference=clock+timedelta(milliseconds=frame["startMs"])
    error=abs((stamp(kw)-reference).total_seconds())*1000
    need(error<=tolerance,"HEADER_BRIDGE_CLOCK_ALIGNMENT")
    need(signature(file.lstat())==signature(before),"HEADER_BRIDGE_CHANGED")
    return read["headerSha256"],error,signature(before)


def run(design_path,plan_path,telemetry_path,originals):
    intake=module(INTAKE,INTAKE_PIN)
    header=module(READER,HEADER_PIN)["header"]
    raw_design=design_path.read_bytes()
    need(digest(raw_design)==intake["DESIGN"],"FROZEN_DESIGN_PIN")
    plan=json.loads(plan_path.read_bytes())
    sessions=json.loads(telemetry_path.read_bytes())
    design=json.loads(raw_design)["prospectiveDesign"]
    roots=originals.resolve(strict=True)
    tolerance=plan["headerTimeToleranceMs"]
    need(type(tolerance) is int and 0<=tolerance<=1000,"HEADER_BRIDGE_CLOCK_TOLERANCE")
    observations=intake["validate"](plan,sessions,design)
    records={}

    for session in sessions:
        sync=session["clockAlignmentAttestationSha256"]
        need(isinstance(sync,str) and PIN.fullmatch(sync),"HEADER_BRIDGE_CLOCK_REFERENCE")
        reference=datetime.fromisoformat(session["startUtc"].replace("Z","+00:00")).astimezone(timezone.utc)
        for block in session["blocks"]:
            for frame in (block["prior"],*block["frames"]):
                records[frame["name"]]=crosscheck(roots,frame,reference,tolerance,header)

    expected=observations.pop("files")
    need(set(expected)==set(records) and len({row[0] for row in records.values()})==len(expected),
         "HEADER_BRIDGE_ROSTER")
    intake["verify_files"](roots,expected)
    need(all(signature((roots/name).lstat())==row[2] for name,row in records.items()),
         "HEADER_BRIDGE_CHANGED")
    return dict(schema="BKL051_F06_TELEMETRY_XISF_BRIDGE_V1",**observations,
                checkedHeaders=len(records),maxHeaderStartErrorMs=max(row[1] for row in records.values()),
                externalClockAttestationVerified=False,externalCameraAttestationVerified=False,
                nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    design_path,plan_path,telemetry_path,originals,out=map(Path,sys.argv[1:])
    result=run(design_path,plan_path,telemetry_path,originals)
    with out.open("x", encoding="utf-8",newline="\n") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")