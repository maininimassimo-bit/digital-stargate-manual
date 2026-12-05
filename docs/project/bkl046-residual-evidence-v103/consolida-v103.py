from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha1,sha256
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys

REPO="maininimassimo-bit/digital-stargate-manual"
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,scientificAxesOpen=25,
              scientificFamiliesOpen=7,scientificClosures=0)
PREV_COMMIT = "fb9df692164a258794bc6f72744014fb51f163e9"
PREV_LEDGER = "0d9c954b7b94f0b18d7d856046524ebcea512e324e566f4efee15515adeb794c"
PREV_KNOWLEDGE = "7af082a5abc5170ff4d798edbee8c1d3c35eec4032c8d621b909e8d769da02b2"
BASE_KNOWLEDGE = "65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"

def source(commit, folder, leaf, local, pin, prefix=""):
    return commit, f"bkl046-ic1805-{folder}/{leaf}", local, local, prefix+leaf, "", pin

SOURCES = {
    "overlapSeams": source("f2d9ea932cbab33ef98d7ac3eb0b14f1110dee27","igaps-seam-recovery-v1",
        "riscontro-verificato.json","IGAPS-giunzioni-v1","231ac9a651280a3e75d409555c45fefea725397789f2f39191b055a144095350"),
    "modeledLineLeakage": source("fc6c5755f52b6c6b42dc991b8564acd70df7f16b","igaps-line-leakage-v1",
        "riscontro.json","IGAPS-riga-v1","60776ed57f1fad7d34499678654e8ef42bc43775695390a62e0e526ddc590fc1"),
    "physicalInjection": source("147997f396b84e7709c7879e8bfef258d46eb063","igaps-physical-injection-v2",
        "riscontro.json","IGAPS-iniezione-v2","fbbd0e8f3997ab6662eaa0533c826b769289b87b14786ad49cd9e603d24a4db6"),
    "heldoutSeams": source("049822284fe93bfed0aa423784cec971c68e891a","igaps-heldout-seams-v1",
        "riscontro.json","IGAPS-campi-riservati-v1","cff2a2811e43e8b028a911b80d1b62a2552be64dbccc402ec5c6401a9dd99a6a","analysis/"),
    "circularPsf": source("c4436c5b738458dc764003187f151b69af5c263e","igaps-empirical-psf-v1",
        "riscontro-verificato.json","IGAPS-psf-v1","1183abf1a9ef117e7d7222ae6bf89e8e57cb09bcbcbad6d248b2ca806b1be6a2"),
    "ellipticalPsf": source("8455ecf93fda25cb0f82d20142b6b206a691f5c5","igaps-elliptical-psf-transfer-v1",
        "riscontro-verificato.json","IGAPS-psf-ellittica-v1","ad2610568911beb60d480e277e3fc6cf7cd14c0e56623f56667c439050b57708"),
    "empiricalBlendGrid": source("cf2f7d420d3d374a54c01f8b400e36a9436a42a4","igaps-empirical-stellar-blends-v1",
        "riepilogo.json","IGAPS-blend-v1","790ae2f646317ee660fb46be774589e8d8eb00f829de3eba2e24dd6276733062"),
    "realRBandPairs": source("dd3e8d2979ec4333927f6c916da354976e74bbe1","real-stellar-pairs-v1",
        "riscontro.json","coppie-reali-v1","9e154926be3d668bdf9f8138db6380d19a32ae1238fbe1d61d4b76173a47151d","analysis/"),
    "realPairReferenceSelection": source("dd3e8d2979ec4333927f6c916da354976e74bbe1","real-stellar-pairs-v1",
        "riscontro-associazioni.json","coppie-reali-v1","9e154926be3d668bdf9f8138db6380d19a32ae1238fbe1d61d4b76173a47151d","analysis/"),
}
AXES = {
    "DIFFUSE_BACKGROUND/1": ("physicalInjection","heldoutSeams","modeledLineLeakage"),
    "DIFFUSE_BACKGROUND/3": ("overlapSeams","heldoutSeams","physicalInjection"),
    "FILTER_COLOR/3": ("circularPsf","ellipticalPsf","empiricalBlendGrid"),
    "PSF_PIXEL/2": ("ellipticalPsf",),
    "PSF_PIXEL/3": ("circularPsf","ellipticalPsf"),
    "PSF_PIXEL/4": ("empiricalBlendGrid","realRBandPairs","realPairReferenceSelection"),
    "SATURATION_BLEND/2": ("empiricalBlendGrid","realRBandPairs","realPairReferenceSelection"),
}
ANCHORS = {
    "ledgerV102": (PREV_COMMIT,"bkl046-residual-evidence-v102/rendiconto-v102.json"),
    "knowledgeV102": (PREV_COMMIT,"bkl046-residual-evidence-v102/conoscenza-v102.json"),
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


def file_sha(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def verify_source(item, volume, mirror, raw):
    _, _, suffix, zip_suffix, member, h_sub, expected = item
    archive = "BKL046-IC1805-" + zip_suffix + ".zip"
    local = volume / ("BKL046-IC1805-" + suffix) / archive
    remote = mirror / h_sub / archive
    for path in (local, remote):
        if file_sha(path) != expected:
            raise ValueError(f"Archive hash differs: {path}")
        with ZipFile(path) as stored:
            if stored.namelist().count(member) != 1 or stored.read(member) != raw:
                raise ValueError(f"Archived report differs: {path}")
    return expected



def main():
    root,volume,mirror=map(Path,sys.argv[1:4])
    flag=sys.argv[4]
    if flag not in ("online","offline"):
        raise ValueError("Expected online or offline")
    capture=root/"git"
    capture.mkdir(exist_ok=True)
    refs={**ANCHORS,**SOURCES}
    with ThreadPoolExecutor(max_workers=4) as pool:
        captures=dict(zip(refs,pool.map(lambda row:acquire(
            row[0],*row[1][:2],capture,flag=="offline"),refs.items()),strict=True))
    previous,prior_knowledge=(captures[k][0] for k in ANCHORS)
    if sha(previous)!=PREV_LEDGER or sha(prior_knowledge)!=PREV_KNOWLEDGE:
        raise ValueError("Prior delivery anchors differ")
    past,old=map(json.loads,(previous,prior_knowledge))
    if (past["coverage"]!=COVERAGE or past["knowledgeSha256"]!=PREV_KNOWLEDGE
            or old["baseDeliverySha256"]!=BASE_KNOWLEDGE
            or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]
            or len(past["axes"])!=COVERAGE["scientificAxesOpen"]
            or len(past["ownerCriteria"])!=COVERAGE["ownerCriteriaOpen"]
            or not all(r["open"] for r in past["axes"])
            or not all(r["status"]=="NOT_YET_SATISFIED" for r in past["ownerCriteria"])):
        raise ValueError("Prior completion classification differs")
    docs,pins={},{}
    for key,description in SOURCES.items():
        raw,pin=captures[key]
        docs[key]=json.loads(raw)
        doc=docs[key]
        if doc.get("scienceClosures",doc.get("scientificClosures"))!=0 or doc["nativeExecutions"]!=0:
            raise ValueError(f"Unexpected closure or native activity: {key}")
        pins[key]=dict(pin,archiveSha256=verify_source(description,volume,mirror,raw))
    src=SOURCES["empiricalBlendGrid"]
    blend=docs["empiricalBlendGrid"]
    bundle="BKL046-IC1805-"+src[3]+".zip"
    with ZipFile(mirror/bundle) as z:
        raw=z.read("riscontro-completo.json")
        if sha(raw)!=blend["fullReportSha256"] or len(json.loads(raw)["trials"])!=blend["scoredMethodCases"]:
            raise ValueError("Case-level blend archive differs")
    seam=docs["overlapSeams"]
    clear=[s for t in seam["trials"] for m in t["results"] for s in m.get("signal",[])
           if s["rFraction"]==0]
    discrepancy=sum(abs(s["fluxRecovery"]-1)>.05 or s["shapeRelativeL2"]>.05 for s in clear)
    injection=docs["physicalInjection"]["summary"]
    heldout=docs["heldoutSeams"]
    scored=[r for r in docs["realRBandPairs"]["records"] if r["state"]=="SCORED"]
    r_values=[m["absoluteFractionalDifference"] for r in scored for m in r["fits"].values()
              if m["state"]=="SCORED"]
    ellipt=docs["ellipticalPsf"]["comparisons"]
    shape_wins={kind:sum(r["metricsP50P90"][f"{kind}-elliptical"]["halfL1"][0]<
                         r["metricsP50P90"][f"{kind}-circular"]["halfL1"][0] for r in ellipt)
                for kind in ("local","transferred")}
    if discrepancy!=99 or len(clear)!=132 or len(ellipt)!=8 or len(scored)!=5 or len(r_values)!=10:
        raise ValueError("Unexpected experiment scope")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V103",baseVersion=old["baseVersion"],
        baseDeliverySha256=BASE_KNOWLEDGE,baseLocatorSha256=old["baseLocatorSha256"],
        parentSha256=PREV_KNOWLEDGE,finalKnowledgeAccepted=False,scientificClosures=0,sourcePins=pins,
        findings=dict(
            sampleVersusMedianSeamResponse=dict(total=len(clear),outside5Percent=discrepancy),
            modeledLineLeakage=docs["modeledLineLeakage"]["HalphaOnly"],
            injection=injection,heldoutSeams=dict(summary=heldout["summary"],overlaps=heldout["overlaps"]),
            circularPsf=docs["circularPsf"]["results"],
            ellipticalPsf=dict(medianResidualWins=shape_wins,comparisons=ellipt),
            empiricalBlends=dict(cohorts=blend["cohorts"],results=blend["overall"]),
            realRBandPairs=dict(referencePairs=docs["realRBandPairs"]["referencePairs"],
                pairsMeasured=len({r["candidate"] for r in scored}), measurements=len(scored),
                absoluteFractionalDisagreementRange=[min(r_values),max(r_values)],
                observedSeparationPixelsRange=[min(r["separationPixels"] for r in scored),
                                               max(r["separationPixels"] for r in scored)])),
        outstanding=[
            "Measured differential detector response and external flux standards.",
            "Reliable short-separation and H-alpha reference for blended stars, with uncertainty.",
            "Extended-plus-point-source cases and genuinely independent fields.",
            "Independent launcher reviews, admitted native reproduction, authorized final publication and delivery."])
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V103_ADDENDUM",previousLedgerSha256=PREV_LEDGER,
        knowledgeSha256=sha(kn),additionalSourcePinsV103=pins,
        anchoredSourcesV103={k:captures[k][1] for k in ANCHORS},
        axes=[dict(r,additionalEvidenceV103=AXES.get(r["id"],())) for r in past["axes"]],
        ownerCriteria=[dict(r,additionalEvidenceV103=["knowledgeAddendumV103"] if r["id"] in {
            "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04"}
            else []) for r in past["ownerCriteria"]])
    if {row["id"] for row in ledger["axes"] if row["additionalEvidenceV103"]}!=AXES.keys():
        raise ValueError("Scientific axis mapping differs")
    put(root/"conoscenza-v103.json",kn)
    put(root/"rendiconto-v103.json",encode(ledger))
    entries={name:(root/name).read_bytes() for name in (
        "README.md","consolida-v103.py","conoscenza-v103.json","rendiconto-v103.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v103.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as stored:
            for name,raw in entries.items():
                stored.writestr(name,raw)
    data=archive.read_bytes()
    replica=mirror/archive.name
    put(replica,data)
    for path in (archive,replica):
        with ZipFile(path) as stored:
            if stored.namelist()!=list(entries) or any(stored.read(n)!=v for n,v in entries.items()):
                raise ValueError(f"Archive membership differs: {path}")
    put(root/"custodia.json",encode(dict(archive=archive.name,sha256=sha(data),verifiedCopies=2,
        members={n:sha(v) for n,v in entries.items()})))
    print(json.dumps(dict(mode=flag,archiveSha256=sha(data),verifiedReports=len(pins),
                          coveredAxes=sorted(AXES),closureScope=COVERAGE)))


if __name__=="__main__":
    main()
