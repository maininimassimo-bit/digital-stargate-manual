from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys

REPO="maininimassimo-bit/digital-stargate-manual"
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,scientificAxesOpen=25,
              scientificFamiliesOpen=7,scientificClosures=0)
HEAD="2ff37e45907215e69d36589970fdfee2244be370"
PRIOR_LEDGER="bfcaccd28a6a3695475b0dda150ebf6b9b78875b1fb9423daa97d6ee70b97201"
PRIOR_KNOWLEDGE="c9ca14df4aa516fcc2155d593d1557b41c02932f020ef445236b30315324e576"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
    "productEffect": ("a13b61b1bda0441cef79af2c029aef6de05ac85a","bkl046-wfc3-grw70-11426-paired-products-v1/riscontro.json","GRW70-11426-flt-flc-v1"),
    "flatEffect": ("2ca6abf2d7339bafc99c09d29a7b0eb2f1465824","bkl046-wfc3-grw70-11426-controlled-flat-v1/riscontro.json","GRW70-11426-flat-v1"),
    "program12698": ("3df55eaff95e437fdd5c59e047f74886562527ac","bkl046-wfc3-grw70-12698-screening-v1/riscontro.json","GRW70-12698-v1"),
    "gaia12698": ("3df55eaff95e437fdd5c59e047f74886562527ac","bkl046-wfc3-grw70-12698-screening-v1/riscontro-gaia.json","GRW70-12698-v1"),
    "hotCores": ("1e7aeda8168399ea503629429ee0d67ca046a0fb","bkl046-wfc3-grw70-12698-detector-dq-recurrence-v1/riscontro.json","GRW70-12698-DQ-v1"),
    "hotFootprints": (HEAD,"bkl046-wfc3-grw70-12698-detector-dq-footprint-v1/riscontro.json","GRW70-12698-copertura-DQ-v1"),
}
ANCHORS={
    "baseline1171": (HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
    "ledgerV99": ("47a7efa9f31a7248c4371e95df0440e650f4f70b","bkl046-residual-evidence-v99/rendiconto-v99.json",PRIOR_LEDGER),
    "knowledgeV99": ("47a7efa9f31a7248c4371e95df0440e650f4f70b","bkl046-residual-evidence-v99/conoscenza-v99.json",PRIOR_KNOWLEDGE),
}
def sha(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def put(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)

def acquire(key,oid,path,capture,offline):
    leaf=capture/(key+".json")
    if leaf.exists() and offline:
        record=json.loads(leaf.read_bytes())
    elif offline:
        raise FileNotFoundError(leaf)
    else:
        meta=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/docs/project/{path}?ref={oid}"]))
        if meta["path"]!="docs/project/"+path:
            raise ValueError("Git path differs")
        blob=meta if meta.get("encoding")=="base64" else json.loads(check_output(
            ["gh","api",f"repos/{REPO}/git/blobs/{meta['sha']}"]))
        record=dict(commit=oid,path=path,gitBlob=meta["sha"],content=blob["content"].replace("\n",""))
        put(leaf,encode(record))
    if (record["commit"],record["path"])!=(oid,path):
        raise ValueError(f"Captured path differs: {key}")
    raw=b64decode(record["content"],validate=True)
    blob_id=sha1(f"blob {len(raw)}\0".encode()+raw,usedforsecurity=False).hexdigest()
    if blob_id!=record["gitBlob"]:
        raise ValueError(f"Git blob digest differs: {key}")
    return raw,dict(commit=oid,path="docs/project/"+path,sha256=sha(raw),gitBlob=blob_id)

def archive_source(volume,mirror,key,source,raw):
    leaf="BKL046-WFC3-"+source
    archive=leaf+".zip"
    root=volume/leaf
    member=SOURCES[key][1].split("/")[-1]
    local=root/archive
    remote=mirror/("DSG-Shared-"+leaf)/archive
    content=local.read_bytes()
    notice=json.loads((root/"custodia.json").read_bytes())
    if notice["sha256"]!=sha(content) or content!=remote.read_bytes():
        raise ValueError(f"Custody differs: {key}")
    with ZipFile(local) as z:
        if z.namelist().count(member)!=1 or z.read(member)!=raw:
            raise ValueError(f"Local report differs from GitHub: {key}")
    return sha(content)

def main():
    root,volume,h=map(Path,sys.argv[1:4])
    flag=sys.argv[4]
    if flag not in ("online","offline"):
        raise ValueError("Mode must be online or offline")
    capture=root/"git"
    capture.mkdir(exist_ok=True)
    jobs={**ANCHORS,**SOURCES}
    with ThreadPoolExecutor(max_workers=4) as pool:
        captures=dict(zip(jobs,pool.map(lambda row:acquire(row[0],*row[1][:2],capture,flag=="offline"),jobs.items()),strict=True))
    for k,(_,_,pin) in ANCHORS.items():
        if sha(captures[k][0])!=pin:
            raise ValueError(f"Historical anchor differs: {k}")
    locator=json.loads(captures["baseline1171"][0])
    if locator["version"]!="1.171" or locator["knowledge"]["sha256"]!=VERSION or locator["knowledge"]["bytes"]!=3030957683:
        raise ValueError("Published locator identifies another baseline")
    source_pins={}
    docs={}
    for key,(_,_,label) in SOURCES.items():
        raw,info=captures[key]
        docs[key]=json.loads(raw)
        source_pins[key]=dict(info,archiveSha256=archive_source(volume,h,key,label,raw))
        if docs[key].get("scientificClosures")!=0:
            raise ValueError(f"Prior closure state differs: {key}")
    past=json.loads(captures["ledgerV99"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    products,flat,primary,gaia,cores,footprints=(docs[k] for k in SOURCES)
    previous=json.loads(captures["knowledgeV99"][0])
    if previous["baseDeliverySha256"]!=VERSION or previous["scientificClosures"]!=0:
        raise ValueError("Knowledge lineage differs")
    original=previous["findings"]["nominalNoise"]
    if products["exposureStates"]!={"PAIRED":6}:
        raise ValueError("FLT/FLC completeness differs")
    for p,f in zip(products["dithers"],flat["exposures"],strict=True):
        if p["dither"]!=f["dither"] or {k:v["file"] for k,v in p["bands"].items()}!={k:v["file"] for k,v in f["bands"].items()}:
            raise ValueError("Product and flat exposure identity differs")
    for color,r in original.items():
        nominal=r["ditherDifferenceMmag"]
        if max(abs(products["summary"][color]["nominalFLCMmag"]-nominal),
               abs(flat["summary"][color]["originalMmag"]-nominal))>1e-8:
            raise ValueError("Historical contrast does not replay")
    exposures={r["file"]:r for r in primary["rows"] if r["file"] is not None}
    if len(exposures)!=72 or len({r["visit"] for r in exposures.values()})!=12 or primary["qualifiedVisits"] or gaia["summary"]["transferUVIS1"]:
        raise ValueError("12698 cohort differs")
    rejected={r["file"] for g in gaia["groups"] for r in g.get("crossBandStates",{}).values() if r["state"]=="CORE_DQ"}
    if rejected!={r["file"] for r in cores["frames"]} or cores["summary"]["saturatedFrames"]!=0:
        raise ValueError("Rejected-core cohort differs")
    repeated={(r["chip"],r["x"],r["y"]):{e["file"] for e in r["evidence"]}
              for r in cores["hotPixels"] if len(r["visits"])>1}
    if len(repeated)!=3 or len(footprints["locations"])!=3:
        raise ValueError("Repeated coordinate cohort differs")
    for point in footprints["locations"]:
        key=(point["chip"],point["x"],point["y"])
        if {r["file"] for r in point["frames"]}!=exposures.keys():
            raise ValueError("Footprint roster differs")
        actual={r["file"] for r in point["frames"] if r["state"]=="HOT"}
        if not repeated[key]<=actual or len(actual)!=point["hot"]:
            raise ValueError("Hot-pixel footprint does not preserve rejected-core matches")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V100",baseVersion="1.171",baseDeliverySha256=VERSION,
                   baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,scientificClosures=0,
                   finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(iaau61ProductEffects=products["summary"],iaau61PredecessorFlat=flat["summary"],
                                 program12698=dict(flcFiles=len(exposures),visits=12,qualifiedTriplets=0,
                                    usableDitherGroups=gaia["summary"]["ditherGroups"],
                                    rejectedCores=cores["summary"],hotPixelFootprints=footprints["summary"])),
                   remaining="Independent admitted visits with data quality control, independent uncertainty estimates, native admission and verified full corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V100_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV100=list(source_pins)
                    if row["id"]=="FILTER_COLOR/2" else []) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV100=["knowledgeAddendumV100"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV100=source_pins,anchoredSourcesV100={k:captures[k][1] for k in ANCHORS})
    if sum(bool(row["additionalEvidenceV100"]) for row in ledger["axes"])!=1:
        raise ValueError("Missing unique FILTER_COLOR/2 axis")
    put(root/"conoscenza-v100.json",kn)
    put(root/"rendiconto-v100.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v100.py","conoscenza-v100.json","rendiconto-v100.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v100.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v100"
    mirror.mkdir(exist_ok=True)
    put(mirror/archive.name,raw)
    for path in (archive,mirror/archive.name):
        with ZipFile(path) as z:
            if z.namelist()!=list(entries) or any(z.read(n)!=data for n,data in entries.items()):
                raise ValueError(f"Replayed archive members differ: {path}")
    put(root/"custodia.json",encode(dict(archive=archive.name,sha256=sha(raw),verifiedCopies=2,
                                         members={n:sha(b) for n,b in entries.items()})))
    print(json.dumps(dict(mode=flag,closureScope=COVERAGE,verifiedSources=len(source_pins),archiveSha256=sha(raw)),sort_keys=True),flush=True)
if __name__=="__main__":
    main()





