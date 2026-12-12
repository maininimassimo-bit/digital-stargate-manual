"""Build and independently verify the residual exact-byte custody package."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
HEAD = "2128b66cbe54ab2793b138a4b61fa086c35d0394"

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def transfer(source, size, destination=None):
    sha = hashlib.sha256()
    blob = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    count = 0
    while block := source.read(1024**2):
        sha.update(block)
        blob.update(block)
        count += len(block)
        if destination is not None:
            destination.write(block)
    return dict(bytes=count,sha256=sha.hexdigest(),gitBlob=blob.hexdigest())

def verified_members(capsule, report):
    if digest(capsule) != CAPSULE_SHA:
        raise ValueError("Unexpected archival capsule digest")
    state = json.loads(report.read_bytes())
    summary = state["summary"]
    if (summary["head"] != HEAD or summary["exactPublishedReports"] != 662
            or summary["pendingExactReports"] != 46 or summary["archiveSha256"] != CAPSULE_SHA):
        raise ValueError("Unexpected remote baseline")
    with zipfile.ZipFile(capsule) as original:
        names=original.namelist()
        if len(set(names)) != len(names):
            raise ValueError("Duplicate archive member")
        manifest=json.loads(original.read("manifest.json"))
        by_id={row["ordinal"]:row for row in manifest["reports"]}
    remaining=[]
    for row in state["reports"]:
        if row["exactPaths"]:
            continue
        source=by_id[row["ordinal"]]
        name=source["filename"]
        if (row["sha256"] != source["sha256"] or row["name"] != name
                or not re.fullmatch(r"[A-Za-z0-9._-]+\.json",name)):
            raise ValueError("Manifest differs from inventory")
        remaining.append(dict(ordinal=row["ordinal"],file=f'{row["ordinal"]:04d}-{name}',bytes=row["bytes"],
                              sha256=row["sha256"],gitBlob=row["gitBlob"]))
    if (len(remaining)!=46 or len({r["file"] for r in remaining})!=46
            or sum(r["bytes"] for r in remaining)!=summary["pendingExactBytes"]):
        raise ValueError("Residual coverage differs from verified tree")
    return remaining

def manifest_bytes(rows):
    return json.dumps(dict(schema="BKL046_V1146_EXACT_RESIDUAL_CUSTODY_V1",head=HEAD,
                           sourceCapsuleSha256=CAPSULE_SHA,rows=rows),
                      sort_keys=True,indent=2).encode("utf-8")+b"\n"

def archive_entry(name):
    entry=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
    entry.compress_type=zipfile.ZIP_DEFLATED
    entry.external_attr=0o600<<16
    return entry

def expected(row):
    return {key:row[key] for key in ("bytes","sha256","gitBlob")}

def build(capsule, target, rows):
    with zipfile.ZipFile(capsule) as original, zipfile.ZipFile(target,"x") as archive:
        archive.writestr(archive_entry("manifest.json"),manifest_bytes(rows),compresslevel=6)
        for row in rows:
            name=f'objects/{row["sha256"]}.json'
            with original.open(name) as source, archive.open(archive_entry(row["file"]),"w") as dest:
                if transfer(source,row["bytes"],dest)!=expected(row):
                    raise ValueError(f'Original mismatch for ordinal {row["ordinal"]}')

def verify(path, rows):
    with zipfile.ZipFile(path) as archive:
        if archive.namelist()!=["manifest.json",*(r["file"] for r in rows)]:
            raise ValueError("Unexpected custody package membership")
        if archive.read("manifest.json")!=manifest_bytes(rows):
            raise ValueError("Custody package manifest mismatch")
        for row in rows:
            with archive.open(row["file"]) as source:
                if transfer(source,row["bytes"])!=expected(row):
                    raise ValueError(f'Custody mismatch for ordinal {row["ordinal"]}')
    length=path.stat().st_size
    return dict(schema="BKL046_V1146_RESIDUAL_CUSTODY_READBACK_V732",head=HEAD,
                containedOriginals=len(rows),uncompressedBytes=sum(r["bytes"] for r in rows),
                archiveBytes=length,archiveSha256=digest(path),
                sourceCapsuleSha256=CAPSULE_SHA,allMemberBytesVerified=True,
                githubOriginalsBefore=662,githubUploadPerformed=False)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","verify"))
    parser.add_argument("capsule",type=Path)
    parser.add_argument("report",type=Path)
    parser.add_argument("target",type=Path)
    args=parser.parse_args()
    rows=verified_members(args.capsule,args.report)
    if args.mode=="build":
        build(args.capsule,args.target,rows)
    else:
        print(json.dumps(verify(args.target,rows),indent=2))