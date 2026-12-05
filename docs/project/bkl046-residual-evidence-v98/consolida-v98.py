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
HEAD="51ae6ae0cd6f35032884ce2d841d38554cdaebe1"
PRIOR_LEDGER="dfb3ea3dcce5e8ab167f13bdd17a20041a8c8d5c88506837ce15406fd7e2ea3e"
PRIOR_KNOWLEDGE="e7bb2f77fd231b32a2749f605afabf3bb5528ebc28429e3e6ba6a04c3ebb4c0c"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
    "gd71": ("74231d5db4c02266d9b105e73989199284c8faa4","bkl046-wfc3-gd71-catalog-screening-v1/riconciliazione.json","GD71-censimento-v1"),
    "g191Standard": ("58ba9e2175b8aa4e030e51513ea26ce1144c0a9b","bkl046-wfc3-g191b2b-standard-visit-screening-v1/riconciliazione.json","G191B2B-visite-v1"),
    "g191Spatial": (HEAD,"bkl046-wfc3-g191b2b-spatial-program-screening-v1/riconciliazione.json","G191B2B-spatial-v1"),
    "g191FLTSample": (HEAD,"bkl046-wfc3-g191b2b-spatial-program-screening-v1/metadati-flt.json","G191B2B-spatial-v1"),
}
ANCHORS={
    "baseline1171": (HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
    "ledgerV97": ("54387228df5c4162ee50459ac60ca4ebd480c00c","bkl046-residual-evidence-v97/rendiconto-v97.json",PRIOR_LEDGER),
    "knowledgeV97": ("54387228df5c4162ee50459ac60ca4ebd480c00c","bkl046-residual-evidence-v97/conoscenza-v97.json",PRIOR_KNOWLEDGE),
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
    past=json.loads(captures["ledgerV97"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    gd,standard,spatial,flt=(docs[k] for k in ("gd71","g191Standard","g191Spatial","g191FLTSample"))
    if gd["previousVisits"]+gd["newVisits"]!=gd["totalVisits"] or gd["newQualifiedVisits"]:
        raise ValueError("GD71 visit accounting differs")
    if sum(gd["newOutcomeByChip"].values())!=gd["newFLC"]+len(gd["newMissingAssociations"]):
        raise ValueError("GD71 product accounting differs")
    counts=[standard["previousVisits"],standard["newVisits"],len(standard["spatialVisitsPending"])]
    flcs=[standard["previousFLC"],standard["newFLC"],spatial["productCoverage"]["FLCEntries"]]
    trials=spatial["spatialBlocks"]
    if counts!=spatial["catalogVisitCounts"] or sum(counts)!=spatial["totalVisits"] or flcs!=spatial["flcCounts"]:
        raise ValueError("G191-B2B visit or product accounting differs")
    if {row["visit"] for row in trials}!=set(standard["spatialVisitsPending"]):
        raise ValueError("The spatial census does not cover the pending visit identities")
    if len({a for row in trials for a in row["associations"]})!=len(trials)*3 or any(row["triplets"] for row in trials):
        raise ValueError("Spatial block mapping differs")
    if sum(row["missingFLCAssociations"] for row in trials)!=spatial["spatialOutcomes"]["NO_PUBLIC_FLC"]:
        raise ValueError("Missing FLC accounting differs")
    if spatial["fltsSampled"]!=len(flt["files"]) or spatial["fltsSampledWithoutCTE"]!=sum(
            row["header"]["PCTECORR"]=="OMIT" for row in flt["files"]):
        raise ValueError("FLT sample identity differs")
    previous=json.loads(captures["knowledgeV97"][0])
    if previous["baseDeliverySha256"]!=VERSION or previous["scientificClosures"]!=0:
        raise ValueError("Knowledge lineage differs")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V98",baseVersion="1.171",baseDeliverySha256=VERSION,
                   baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,scientificClosures=0,
                   finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(gd71=dict(visits=gd["totalVisits"],flcs=gd["previousFLC"]+gd["newFLC"],
                                           eligibleVisits=gd["newQualifiedVisits"],reasons=gd["newOutcomeByChip"]),
                                 g191B2B=dict(visits=spatial["totalVisits"],flcs=sum(flcs),
                                             eligibleVisits=standard["newQualifiedVisits"],spatialBlocks=len(trials),
                                             products=spatial["productCoverage"],diagnosticFLT=len(flt["files"]))),
                   remaining="Independent FLC triplets with valid apertures, scientific validation, native authorization and admission, and verified corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V98_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV98=list(source_pins)
                    if row["id"]=="FILTER_COLOR/2" else []) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV98=["knowledgeAddendumV98"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV98=source_pins,anchoredSourcesV98={k:captures[k][1] for k in ANCHORS})
    if sum(bool(row["additionalEvidenceV98"]) for row in ledger["axes"])!=1:
        raise ValueError("Missing unique FILTER_COLOR/2 axis")
    put(root/"conoscenza-v98.json",kn)
    put(root/"rendiconto-v98.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v98.py","conoscenza-v98.json","rendiconto-v98.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v98.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v98"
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



