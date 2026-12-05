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
HEAD="2a07c04007e1b7be244182416fa10afabb62d9cb"
PRIOR_LEDGER="c4b2df5a12b7b9d91bf24ccf1eb385c9030084de6e3fb33b60e767f337946830"
PRIOR_KNOWLEDGE="6c7c7fac6fa55d59bd8dd7897f851b3e657530f92b7e031c5cc6f7728706afa5"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
    "screen": ("99f931d3de7e79aea264035ce171cedf84b52f55","bkl046-wfc3-grw70-11426-screening-v1/riconciliazione.json","GRW70-11426-v1"),
    "headerCenter": ("bc6b63b3cd9f2363ea79d40223eaaa7aa9d21449","bkl046-wfc3-grw70-11426-crossband-centering-v1/riscontro.json","GRW70-11426-centro-v1"),
    "gaiaCenter": ("edd835a2b7dd63e5db82b8ed7434ee2c84f07c8a","bkl046-wfc3-grw70-11426-propagated-seed-v1/riscontro.json","GRW70-11426-Gaia-v1"),
    "ditherNoise": ("76a851161accb5124b80dcd41ba8745d14e6341d","bkl046-wfc3-grw70-11426-dither-noise-v1/riscontro.json","GRW70-11426-incertezza-v1"),
    "centerGrid": ("db78547ec236c06c8eb5855b9ad14bd6d90f1af0","bkl046-wfc3-grw70-11426-centering-sensitivity-v1/riscontro.json","GRW70-11426-microcentro-v1"),
    "fractionalArea": (HEAD,"bkl046-wfc3-grw70-11426-fractional-aperture-v1/riscontro.json","GRW70-11426-aire-v1"),
}
ANCHORS={
    "baseline1171": (HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
    "ledgerV98": ("20cca1565c06e8568b1b1626897c0cdbad89caf5","bkl046-residual-evidence-v98/rendiconto-v98.json",PRIOR_LEDGER),
    "knowledgeV98": ("20cca1565c06e8568b1b1626897c0cdbad89caf5","bkl046-residual-evidence-v98/conoscenza-v98.json",PRIOR_KNOWLEDGE),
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
    past=json.loads(captures["ledgerV98"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    screened,header,gaia,noise,grid,area=(docs[k] for k in SOURCES)
    if screened["qualifiedVisits"] or screened["totalVisits"]!=14 or sum(screened["stateCounts"].values())!=screened["flcFiles"]:
        raise ValueError("Primary screening scope differs")
    if header["summary"]["acceptedVisits"] or header["summary"]["fixedCorrectionMmag"]!=screened["predictionUVIS1Mmag"]:
        raise ValueError("Cross-band baseline scope differs")
    if header["summary"]["frameStates"]!={"DONOR_SUPPORT_REFUSED":66} or gaia["summary"]["headerDonors"]!=0:
        raise ValueError("Header donor baseline differs")
    retrieved=[g for g in gaia["groups"] if "crossBandGrowthMmag" in g]
    if len(retrieved)!=2 or len(noise["dithers"])!=2 or len(grid["dithers"])!=2 or len(area["dithers"])!=2:
        raise ValueError("Dither scope differs")
    for gaia_group, noise_group, grid_group, area_group in zip(retrieved,noise["dithers"],grid["dithers"],area["dithers"],strict=True):
        if (gaia_group["visit"],gaia_group["chip"])!=("iaau61",1):
            raise ValueError("Physical visit or chip differs")
        if any(g["dither"]!=gaia_group["dither"] for g in (noise_group,grid_group,area_group)):
            raise ValueError("Dither identity differs")
        for band, estimate in noise_group["states"].items():
            if estimate["file"]!=gaia_group["crossBandStates"][band]["file"]:
                raise ValueError("Noise input exposure differs")
            original={tuple(row["offsetPx"]):row for row in grid_group["states"][band]}
            for row in area_group["states"][band]:
                if row["state"]=="VALID" and row["integerGrowthMmag"]!=original[tuple(row["offsetPx"])]["growthMmag"]:
                    raise ValueError("Integer contrast differs on shared support")
    for color, result in noise["summary"].items():
        if abs(grid["summary"][color]["nominalMmag"]-result["ditherDifferenceMmag"])>1e-8:
            raise ValueError("Nominal contrast differs")
    previous=json.loads(captures["knowledgeV98"][0])
    if previous["baseDeliverySha256"]!=VERSION or previous["scientificClosures"]!=0:
        raise ValueError("Knowledge lineage differs")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V99",baseVersion="1.171",baseDeliverySha256=VERSION,
                   baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,scientificClosures=0,
                   finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(cohort=dict(visits=screened["totalVisits"],flcFiles=screened["flcFiles"],
                                             initiallyQualifiedVisits=screened["qualifiedVisits"]),
                                 gaia=gaia["summary"],nominalNoise=noise["summary"],centeringGrid=grid["summary"],
                                 fractionalArea=area["summary"],fractionalSupport=area["offsetOutcomes"]),
                   remaining="Additional independent visits, centering and detector uncertainty, native authorization and admission, and verified corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V99_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV99=list(source_pins)
                    if row["id"]=="FILTER_COLOR/2" else []) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV99=["knowledgeAddendumV99"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV99=source_pins,anchoredSourcesV99={k:captures[k][1] for k in ANCHORS})
    if sum(bool(row["additionalEvidenceV99"]) for row in ledger["axes"])!=1:
        raise ValueError("Missing unique FILTER_COLOR/2 axis")
    put(root/"conoscenza-v99.json",kn)
    put(root/"rendiconto-v99.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v99.py","conoscenza-v99.json","rendiconto-v99.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v99.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v99"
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




