"""Reconcile current evidence, preserving the full residual ledger parent."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

root,h,output,mode=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]
repo="maininimassimo-bit/digital-stargate-manual"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def member(path,expected,name):
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
            raise ValueError(f"Archive changed: {path.name}")
    with ZipFile(path) as z:
        return z.read(name)


def reconcile(entry):
    path=h/entry["archive"]
    local=member(path,entry["archiveSha256"],entry["entry"])
    cache=root/"readback"/(entry["id"]+".json")
    if mode=="online":
        reply=subprocess.run(["gh","api",f"repos/{repo}/contents/{entry['path']}?ref={entry['commit']}"],
                             capture_output=True,check=True)
        with cache.open("xb") as f:
            f.write(reply.stdout)
    item=json.loads(cache.read_bytes())
    remote=base64.b64decode(item["content"],validate=False)
    oid=hashlib.sha1(f"blob {len(remote)}\0".encode()+remote).hexdigest()
    if item["encoding"]!="base64" or oid!=item["sha"] or item["path"]!=entry["path"] or remote!=local:
        raise ValueError(f"Git/H parity lost for {entry['id']}")
    data=json.loads(remote)
    if data["scientificClosures"]!=0 or data["nativeExecutions"]!=0:
        raise ValueError("Unexpected change in closure or execution status")
    return data,dict(id=entry["id"],gitCommit=entry["commit"],path=entry["path"],gitBlob=oid,
                     byteCount=len(remote),sha256=sha(remote),archiveSha256=entry["archiveSha256"])


def main():
    if mode not in ("online","offline"):
        raise ValueError("Unknown mode")
    raw=(root/"fonti.json").read_bytes()
    spec=json.loads(raw)
    parent_bytes=member(h/spec["parentArchive"],spec["parentArchiveSha256"],"rendiconto-VM-v67.json")
    if sha(parent_bytes)!=spec["parentReportSha256"]:
        raise ValueError("Parent ledger changed")
    old=json.loads(parent_bytes)
    wanted={"requirements":4920,"criteria":14521,"families":7,"axes":25,"ownerCriteriaOpen":19,"scientificClosures":0}
    if any(old["scope"][key]!=value for key,value in wanted.items()) or len(old["ownerCriteria"])!=19 or len(old["axes"])!=25:
        raise ValueError("Scope changed")
    if mode=="online":
        (root/"readback").mkdir()
    data={}
    evidence=[]
    for source in spec["sources"]:
        report, receipt=reconcile(source)
        data[source["id"]]=report
        evidence.append(receipt)
    axes={}
    for key,obj in old["axes"].items():
        if not obj["open"] or not obj["literalClosureCriterion"]:
            raise ValueError(f"Unexpected closure {key}")
        axes[key]=dict(title=obj["title"],state="OPEN",priorLedgerKey=key,
                       closureCriterion=obj["literalClosureCriterion"],inheritedEvidenceCardCount=len(obj["inheritedCardIds"]),
                       priorEvidenceUpdateCount=sum(name.startswith("newEvidence") for name in obj))
    native=["CFA_DITHER_DRIZZLE/3","CFA_DITHER_DRIZZLE/4","NOISE_FLUX/3","VERSION_BACKEND/1","VERSION_BACKEND/2","VERSION_BACKEND/3"]
    for key in axes:
        axes[key]["workGroup"]=("CFA_NOISE" if key.startswith(("CFA_","NOISE_")) else
                                "PSF_SATURATION" if key.startswith(("PSF_","SATURATION_")) else
                                "DIFFUSE_FILTER" if key.startswith(("DIFFUSE_","FILTER_")) else "VERSION_BACKEND")
        axes[key]["stream34SharedDependency"]=key in native
    axes["PSF_PIXEL/2"]["newEvidence"]=["orionAndCalspec","realSaturatedRecompositionSubpixel"]
    for key in ("PSF_PIXEL/4","SATURATION_BLEND/1","SATURATION_BLEND/2"):
        axes[key]["newEvidence"]=["orionAndCalspec"]
    axes["SATURATION_BLEND/4"]["newEvidence"]=["empiricalMaskTransfer","realSaturatedRecomposition","realSaturatedRecompositionSubpixel"]
    wide=data["realSaturatedRecompositionSubpixel"]["results"]
    primary,replica=wide
    residuals=[v["fluxErrorPct"] for x in primary["cases"] if x["mode"]=="WING_SUBPIXEL"
               for v in x["values"] if v["method"]=="WIDTH_3"]
    if len(residuals)!=2 or primary["supportPixels"]!=313 or not primary["coverageAccepted"] or replica["coverageAccepted"]:
        raise ValueError("Subpixel endpoint state changed")
    knowledge=data["orionAndCalspec"]
    if knowledge["completeStudy"] or knowledge["finalKnowledge"] or knowledge["completeGitHubTransfer"]:
        raise ValueError("Unexpected completion claim")
    report=dict(schema="BKL046_RESIDUAL_LEDGER_V68_APPEND_ONLY",previous=spec["parentReportSha256"],
                previousArchiveSha256=spec["parentArchiveSha256"],inputsSha256=sha(raw),scope=old["scope"],axes=axes,
                ownerCriteria=old["ownerCriteria"],evidence=evidence,scientificClosures=0,nativeExecutions=0,
                newResults=dict(primaryF606wSubpixelWidth3FluxErrorsPct=residuals,
                                primarySupport=primary["supportPixels"],replicaSupport=replica["supportPixels"],
                                replicaAccepted=replica["coverageAccepted"],
                                positivePairConcordance=knowledge["findings"]["celestial"]),
                operationalInterpretation=[
                    "Inherited historical reviews apply only to the subject they signed. Stream34 v11 requires its own authenticated receipts and coordinator admission.",
                    "The H archive and public report match for these exact dossiers. This does not attest the full GitHub transfer or authorize historical capsule redistribution.",
                    "Required scientific closure remains evaluated separately for every axis and every inherited criterion."])
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
