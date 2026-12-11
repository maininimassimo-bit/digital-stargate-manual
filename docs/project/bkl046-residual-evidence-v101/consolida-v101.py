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
HEAD="928d5dfbb8a8252aaf241cb2623c3345ed2d3dc3"
PRIOR_LEDGER="1ea62b36a571cf6000f80e6d28aa08a014650866ac5743e7e25f2c63e81ffa04"
PRIOR_KNOWLEDGE="b4ec3421396e55f648c9c69d482baf026b8276b65771024b6526d61cad283512"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
    "screening": ("eab1f4f99177191c5cc8687c102ca02745598393","bkl046-wfc3-grw70-12333-screening-v1/riscontro.json","GRW70-12333-v1"),
    "gaia": ("eab1f4f99177191c5cc8687c102ca02745598393","bkl046-wfc3-grw70-12333-screening-v1/riscontro-gaia.json","GRW70-12333-v1"),
    "hotFootprints": ("b72171f855191a3fbbbb8ceeb8534590226cca83","bkl046-wfc3-grw70-12333-hot-pixel-transfer-v1/riscontro.json","GRW70-12333-copertura-DQ-v1"),
    "nestedSupport": ("aa44ced89b4fab3bf9ec8acd71ee2d0fd411a39f","bkl046-wfc3-grw70-12333-nested-aperture-veto-v1/riscontro.json","GRW70-12333-supporto-v1"),
    "fixedRadius": ("ce1ec1040864f8953dba81db292a23dd2ca3fab4","bkl046-wfc3-grw70-12333-fixed-radius-color-v1/riscontro.json","GRW70-12333-colore5-v1"),
    "centerGrid": (HEAD,"bkl046-wfc3-grw70-12333-fixed-radius-centering-v1/riscontro.json","GRW70-12333-centro5-v1"),
}
ANCHORS={
    "baseline1171": (HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
    "ledgerV100": ("58fdb717d97b5fc661bbf851b5c4e798418694f2","bkl046-residual-evidence-v100/rendiconto-v100.json",PRIOR_LEDGER),
    "knowledgeV100": ("58fdb717d97b5fc661bbf851b5c4e798418694f2","bkl046-residual-evidence-v100/conoscenza-v100.json",PRIOR_KNOWLEDGE),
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
    past=json.loads(captures["ledgerV100"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    screening,gaia,hot,support,radius,center=(docs[k] for k in SOURCES)
    previous=json.loads(captures["knowledgeV100"][0])
    if previous["baseDeliverySha256"]!=VERSION or previous["scientificClosures"]!=0:
        raise ValueError("Knowledge lineage differs")
    exposures={r["file"]:r for r in screening["rows"] if r["file"] is not None}
    if len(exposures)!=120 or len({r["visit"] for r in exposures.values()})!=20 or screening["qualifiedVisits"]:
        raise ValueError("Screening cohort differs")
    if gaia["summary"]["crossBandCompleteGroups"]:
        raise ValueError("Dual-radius outcome differs")
    groups={(g["visit"],g["chip"],tuple(g["dither"])):g for g in gaia["groups"]}
    rejected={r["file"] for g in groups.values() for r in g.get("crossBandStates",{}).values() if r["state"]=="APERTURE_SUPPORT"}
    if len(rejected)!=59 or rejected!={r["file"] for r in support["frames"]}:
        raise ValueError("Nested-aperture rejection roster differs")
    accepted={(g["visit"],g["chip"],tuple(g["dither"])) for g in support["groups"] if len(g["bandsAt5"])==3}
    measured={(g["visit"],g["chip"],tuple(g["dither"])) for g in radius["dithers"]}
    if len(measured)!=11 or accepted!=measured:
        raise ValueError("Fixed-radius dither roster differs")
    for g in radius["dithers"]:
        pg=groups[g["visit"],g["chip"],tuple(g["dither"])]
        if {k:r["file"] for k,r in g["frames"].items()}!={k:r["file"] for k,r in pg["crossBandStates"].items()}:
            raise ValueError("Fixed-radius exposure roster differs")
    stable=lambda row:(row["chip"],tuple(row["visits"]),row["color"])
    contrast={stable(r):r["differenceMmag"] for r in radius["betweenVisits"]}
    if len(contrast)!=48 or contrast!={stable(r):r["nominalMmag"] for r in center["contrasts"]}:
        raise ValueError("Perturbation baseline differs")
    if any({r["file"] for r in p["frames"]}!=exposures.keys() for p in hot["locations"]):
        raise ValueError("Hot-pixel footprint roster differs")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V101",baseVersion="1.171",baseDeliverySha256=VERSION,
                   baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,scientificClosures=0,
                   finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(program12333=dict(flcFiles=len(exposures),visits=20,qualifiedDualRadiusTriplets=0,
                                    fixedRadiusTriplets=len(accepted),nestedSupport=support["summary"],
                                    fixedRadiusRepeatability=radius["summary"],centeringSensitivity=center["summary"],
                                    hotPixelFootprints=hot["summary"])),
                   remaining="Independent comparisons at both apertures, systematic uncertainties, native admission and verified full corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V101_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV101=list(source_pins)
                    if row["id"]=="FILTER_COLOR/2" else []) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV101=["knowledgeAddendumV101"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV101=source_pins,anchoredSourcesV101={k:captures[k][1] for k in ANCHORS})
    if sum(bool(row["additionalEvidenceV101"]) for row in ledger["axes"])!=1:
        raise ValueError("Missing unique FILTER_COLOR/2 axis")
    put(root/"conoscenza-v101.json",kn)
    put(root/"rendiconto-v101.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v101.py","conoscenza-v101.json","rendiconto-v101.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v101.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v101"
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






