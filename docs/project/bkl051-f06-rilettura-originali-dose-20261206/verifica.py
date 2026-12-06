"""Bind the 32 F06 dose-analysis frames to their original XISF bytes and settings."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import stat

ROOT=Path(__file__).parent.parent
READER=ROOT/"archive-suitability-20261023-r1/header_reader.py"
READER_SHA="7c56fc19fe8838ebeab284171cbb9d95c2e95fb78a9bfe3b106f55e79c040869"
ANALYSIS=ROOT/"BKL051-F06-contrasti-dose-tempi-covarianza-20261206/verifica.py"
ANALYSIS_SHA="ae2dc9d81fcdc8fbd1e25f21cf5ee0f95a2e4cce1fdd2ca0702be34f63b711bb"
SIMPLE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*[.]xisf", re.I)
PIN=re.compile(r"[0-9a-f]{64}")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def module(path,pin):
    content=path.read_bytes()
    need(sha256(content).hexdigest()==pin,f"SOURCE_DIGEST_DIFFERS {path.name}")
    scope={"__name__":"fixed_source","__file__":str(path)}
    exec(compile(content,str(path),"exec"),scope)
    return scope


def signature(info):
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_nlink,
            getattr(info,"st_file_attributes",0))


def read_original(root, entry, geometry, settings, reader):
    name=entry["name"]
    need(bool(SIMPLE.fullmatch(name)),"ORIGINAL_NAME_INVALID")
    file=root/name
    before=file.lstat()
    need(file.resolve(strict=True)==file and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
         not (getattr(before,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0)),
         "ORIGINAL_SCOPE_INVALID")
    h=reader(dict(path=str(file), bytes=before.st_size,mtimeNS=before.st_mtime_ns,fileID=before.st_ino))
    need(h["format"]=="XISF" and len(h["images"])==1,"ORIGINAL_XISF_LAYOUT")
    need(h["headerSha256"]==entry["headerSha256"],"ORIGINAL_HEADER_DIFFERS")
    layout=h["images"][0]
    kind=entry["kind"]
    need(layout.get("geometry")==f"{geometry[0]}:{geometry[1]}:1"
         and layout.get("sampleFormat")=="UInt16" and layout.get("imageType")==kind
         and layout.get("byteOrder","little")=="little" and "compression" not in layout,
         "ORIGINAL_XISF_LAYOUT")
    location=layout.get("location","").split(":")
    need(len(location)==3 and location[0]=="attachment"
         and all(p.isascii() and p.isdecimal() for p in location[1:]),"ORIGINAL_ATTACHMENT_INVALID")
    offset,count=map(int,location[1:])
    need(count==2*geometry[0]*geometry[1] and h["headerBytesRead"]<=offset and
         offset+count==before.st_size,"ORIGINAL_ATTACHMENT_INVALID")
    keywords=h["keywords"]
    for key,value in {"IMAGETYP":kind,"INSTRUME":settings["instrument"]}.items():
        need(keywords.get(key)==[value],f"ORIGINAL_KEYWORD_DIFFERS {key}")
    numeric={"GAIN":settings["gain"],"OFFSET":settings["offset"],"SET-TEMP":settings["temperatureSetpointC"],
             "XBINNING":settings["binning"][0],"YBINNING":settings["binning"][1],
             "EXPTIME":Decimal(settings["durationUs"])/Decimal(1000000)}
    for key,value in numeric.items():
        seen=keywords.get(key,[])
        need(len(seen)==1 and Decimal(seen[0])==Decimal(str(value)),f"ORIGINAL_KEYWORD_DIFFERS {key}")
    with file.open("rb") as stream:
        actual=file_digest(stream,"sha256").hexdigest()
    need(actual==entry["sha256"],"ORIGINAL_STREAM_DIFFERS")
    need(signature(file.lstat())==signature(before),"ORIGINAL_CHANGED_DURING_READ")
    return {"role":kind,"frameSha256":actual,"headerSha256":h["headerSha256"],"bytes":before.st_size},signature(before)


def verify(covariance, timing, inventory, root):
    joined=module(ANALYSIS,ANALYSIS_SHA)["evaluate"](covariance,timing)
    reader=module(READER,READER_SHA)["header"]
    need(inventory["schema"]=="BKL051_F06_EQUAL_DURATION_LAG_DOSE_ORIGINALS_V1","ORIGINAL_INVENTORY_SCHEMA")
    geometry=inventory["geometry"]
    need(len(geometry)==2 and all(type(x) is int and x>0 for x in geometry),"ORIGINAL_GEOMETRY_INVALID")
    expected = {frame:role for session in covariance["sessions"]
                for key,role in (("darkPairs","DARK"),("flatPairs","FLAT"))
                for pair in session[key] for frame in pair["frames"]}
    records=inventory["originals"]
    need(len(records)==len(expected)==32 and set(p["sha256"] for p in records)==set(expected),
         "ORIGINAL_INVENTORY_COVERAGE")
    names={p["name"].casefold() for p in records}
    need(len(names)==32,"ORIGINAL_NAME_REUSED")
    need(all(bool(PIN.fullmatch(p["headerSha256"])) and p["kind"]==expected[p["sha256"]] for p in records),
         "ORIGINAL_INVENTORY_ROLE_OR_HEADER_DIFFERS")
    root=root.resolve(strict=True)
    originals=[]
    held={}
    for entry in records:
        source,identity=read_original(root,entry,geometry,covariance["settings"],reader)
        originals.append(source)
        held[entry["name"]]=identity
    need(len(set(held.values()))==32,"ORIGINAL_IDENTITY_REUSED")
    need(all(signature((root/name).lstat())==p for name,p in held.items()),"ORIGINAL_CHANGED_DURING_AUDIT")
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_ORIGINALS_READBACK_V1",
            "analysisVerifierSha256":ANALYSIS_SHA,"xisfReaderSha256":READER_SHA,
            "originalCount":len(originals),"geometryXY":geometry,"originals":originals,
            "analysis":joined,"xisfStreamAndHeaderVerified":True,
            "captureToTimestampAuthenticated":False,"covariancesRecomputedFromPixels":False,
            "admissionRequested":False,"scientificClosure":False}


def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("covariance","timing","inventory","originals","output"):
        parser.add_argument(name,type=Path)
    opt=parser.parse_args()
    c,t,inv=(x.read_bytes() for x in (opt.covariance,opt.timing,opt.inventory))
    report=verify(json.loads(c),json.loads(t),json.loads(inv),opt.originals)
    report.update(inputSha256={"covariance":sha256(c).hexdigest(),"timing":sha256(t).hexdigest(),
                               "inventory":sha256(inv).hexdigest()})
    with opt.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
