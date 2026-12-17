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
HEAD="e8b57ca28a568208b3a955ca5fe0edea04976a75"
PRIOR_LEDGER="f20265344a4418ec111faf13539da67d0161fb107ee962a20e11c76bb428fd6c"
PRIOR_KNOWLEDGE="61c70f658e99b807467df968fb6a443455f362d4e96298a11fe229d8eb685988"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
 "annulus":("1fe42e50fe03e6e01ada3aacc1a9463f3b2133c5","bkl046-wfc3-gaia-annulus-sky-repeat-v1/riscontro.json","Gaia-anello-ripetibilita-v1"),
 "associationCohort":("6bcf042c6acc78f9246979b08f9b5973455560f5","bkl046-wfc3-sdss134305-and-cohort-reconciliation-v1/riconciliazione.json","SDSS134305-Gaia-v1"),
 "systemWeight":("2058dae28d852f010b684aa71a88b7c367f2a876","bkl046-wfc3-system-response-perturbations-v1/riscontro.json","QE-peso-sistema-v1"),
 "epochGRW70":("1fb5c32a54325dba75b0c504d8d22fd6ff30f9be","bkl046-wfc3-grw70-epoch-throughput-v1/riscontro.json","GRW70-correzione-epoca-v1"),
 "twoStandards":("f6d43437c7653030240be6772c6a9bc436c5c932","bkl046-wfc3-gd153-epoch-compare-uvis1-v1/confronto-UVIS1.json","GD153-correzione-epoca-v1"),
 "noiseGD153":("03d35b1271f3a391fb0e0645b945d34826cbfddd","bkl046-wfc3-gd153-dither-noise-v1/riscontro.json","GD153-incertezza-dither-v1"),
 "noiseGRW70":("18acbef73c6012f2a38c8ff9c87c56c3401c4551","bkl046-wfc3-grw70-visit-noise-v1/riscontro.json","GRW70-incertezza-v1"),
 "detectorLocation":(HEAD,"bkl046-wfc3-grw70-detector-position-flat-v1/riscontro.json","GRW70-posizione-flat-v1"),
}
ANCHORS={
 "baseline1171":(HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
 "ledgerV95":(HEAD,"bkl046-residual-evidence-v95/rendiconto-v95.json",PRIOR_LEDGER),
 "knowledgeV95":(HEAD,"bkl046-residual-evidence-v95/conoscenza-v95.json",PRIOR_KNOWLEDGE),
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
    past=json.loads(captures["ledgerV95"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    radial=docs["annulus"]
    cohort=docs["associationCohort"]
    weight=docs["systemWeight"]
    filters=docs["twoStandards"]
    gd=docs["noiseGD153"]
    grw=docs["noiseGRW70"]
    loc=docs["detectorLocation"]["summary"]
    if cohort["initialHeaderGroups"]!=5 or cohort["strictSamples"]!=0 or len(cohort["groups"])!=5:
        raise ValueError("Independent cohort differs")
    annulus=radial["colorThresholdCounts"]
    if annulus["largeOriginal"]!=13 or annulus["largeReducedBelowThreshold"]!=3:
        raise ValueError("Annulus diagnostic changed")
    max_qe=max(abs(v) for x in weight["summary"].values() for v in x["qeOnly"]["differenceMmag"])
    best={star:filters["stars"][star]["10px/F438W-F814W"]["minimumModes"] for star in ("GD153","GRW70")}
    if best!={"GD153":["official"],"GRW70":["both002"]}:
        raise ValueError("Matched-chip model ordering changed")
    pairs=grw["withinChipVisitComparisons"]
    above=sum(x["deltaOverEstimate"]["medianSector"]>3 for x in pairs)
    if len(pairs)!=96 or above!=18 or loc["above3SameFlat"]!=above:
        raise ValueError("Visit scatter differing from positional replay")
    axes={
        "FILTER_COLOR/2":("systemWeight","epochGRW70","twoStandards","noiseGD153","noiseGRW70","detectorLocation"),
        "FILTER_COLOR/3":("annulus","associationCohort","twoStandards"),
        "PSF_PIXEL/4":("annulus","associationCohort"),
    }
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V96",baseVersion="1.171",baseDeliverySha256=VERSION,baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,
                   scientificClosures=0,finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(annulus=dict(contrasts=annulus,classifiedPixels=radial["uniqueRankedPixels"],scientificUse=False),
                                 externalCohorts=dict(visits=cohort["initialHeaderGroups"],strictSample=cohort["strictSamples"]),
                                 qeOpticalWeightingMaximumDeltaMmag=max_qe,
                                 grwEpochMaximumDeltaMmag=docs["epochGRW70"]["maxEpochPredictionDeltaMmag"],
                                 uvis1MinimaForF438WMinusF814W=best,gd153ColorNoiseEstimateMmag=gd["perColorEstimateRange"],
                                 grw70Pairs=dict(total=len(pairs),above3EstimatedNoise=above,detectorPosition=loc)),
                   remaining="Independent sources, uncertainty beyond ERR and sky, native protocol approvals and admission, and full corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V96_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV96=list(axes.get(row["id"],()))) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV96=["knowledgeAddendumV96"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV96=source_pins,anchoredSourcesV96={k:captures[k][1] for k in ANCHORS})
    put(root/"conoscenza-v96.json",kn)
    put(root/"rendiconto-v96.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v96.py","conoscenza-v96.json","rendiconto-v96.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v96.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v96"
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
