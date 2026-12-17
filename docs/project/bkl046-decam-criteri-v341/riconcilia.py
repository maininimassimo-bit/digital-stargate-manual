from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import check_output
import sys

ROOT=Path("O:/")
H=Path("U:/coordinatore-r4-bkl046")
VERSIONS=tuple(range(306,329))+tuple(range(335,341))
REPO="maininimassimo-bit/digital-stargate-manual"
LAST="e1e1d6cad7101daa806cdeb6ecfc0e2c2735305a"
PREV="7b41e643ad0e9800eda1f6e7ee94ff61cf5321a4acfd1aeF76f88dcd184301e5".lower()

def need(value,message):
    if not value:
        raise ValueError(message)

def sha(path):
    with path.open("rb") as f:
        digest=sha256()
        for data in iter(lambda:f.read(1024*1024),b""):
            digest.update(data)
        return digest.hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def select(version):
    name=f"conoscenza-v{version}.json"
    local=[p/name for p in ROOT.glob(f"BKL046-DECam-*v{version}") if (p/name).is_file()]
    need(len(local)==1,"Ambiguous source "+name)
    path=local[0]
    knowledge=load(path)
    need(knowledge["schema"]==f"BKL046_KNOWLEDGE_ADDENDUM_V{version}","Version schema")
    additions=load(path.parent/f"pubblica-v{version}.json")["variables"]["input"]["fileChanges"]["additions"]
    published=[item["path"] for item in additions if item["path"].endswith("/"+name)]
    need(len(published)==1,"Publication path ambiguity")
    return path,knowledge,published[0]

def remote(version,source,commit,path,digest):
    need(re.fullmatch(r"[a-f0-9]{40}",commit) is not None,"Commit syntax")
    reply=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/{path}?ref={commit}"],timeout=25))
    from base64 import b64decode
    raw=b64decode(reply["content"])
    need(raw==source.read_bytes() and sha256(raw).hexdigest()==digest,"Remote readback "+str(version))

def physical_archive(version,directory,r):
    copies=list(H.glob(f"*v{version}.zip"))+list(H.glob(f"*v{version}/*v{version}.zip"))
    need(len(copies)==1,"Physical archive missing or ambiguous v"+str(version))
    arch=copies[0]
    expected=r.get("archiveSha256")
    if expected is None:
        receipts=[load(p) for p in directory.glob("pubblicazione*.json")]
        expected=next(z["archiveSha256"] for z in receipts if "archiveSha256" in z)
    need(sha(arch)==expected.lower(),"Physical archive digest differs v"+str(version))
    return {"file":arch.relative_to(H).as_posix(),"sha256":expected.lower()}

baseline=ROOT/"BKL046-DECam-criteri-v305/riscontro.json"
need(sha(baseline)==PREV,"Preceding reconciliation changed")
previous=load(baseline)
scope=previous["scopeCarriedForward"]
need(scope=={"requirements":4920,"literalCriteria":14521,"families":7,"axes":25,"ownerCriteria":19},"Scope")
need(all(r["status"]=="NOT_YET_SATISFIED" for r in previous["ownerCriteria"]),"Prior Owner status")
need(len(previous["axes"])==25 and len(previous["ownerCriteria"])==19 and
     not any(r["scientificClosed"] for r in previous["axes"]),"Prior axis status")
sources={n:select(n) for n in VERSIONS}

def crosscheck(n):
    source,knowledge,path=sources[n]
    digest=sha(source)
    if n==340:
        commit=LAST
    elif n==328:
        commit=load(source.parent/"pubblicazione-verificata.json")["commit"]
    else:
        following=sources[n+1][1]["predecessor"]
        need(following["path"]==path,"Predecessor path differs v"+str(n))
        commit=following["commit"]
        if following["sha256"]!=digest:
            need(n==326 and following["sha256"]=="1169d5243b4eb2f4ad9da2b377fba8f0ef5adc099b19dc09fecd4f4f8ddcfa3",
                 "Unknown predecessor digest discrepancy v"+str(n))
            receipt=load(source.parent/"pubblicazione-verificata.json")
            need(receipt["commit"]==commit,"Independent v326 publication receipt differs")
    remote(n,source,commit,path,digest)
    entry=knowledge["decam"]
    axes=entry.get("partialAxes",["FILTER_COLOR/4"] if n>=335 else [])
    if n==340:
        axes=sorted(set(axes)|{"FILTER_COLOR/2"})
    need(axes,"Missing scope v"+str(n))
    predecessor_discrepancy=None if n!=326 or following["sha256"]==digest else {
        "successor":327,"recordedSha256":following["sha256"],"verifiedAtCommit":digest}
    return n,{"commit":commit,"path":path,"knowledgeSha256":digest,"partialAxes":axes,
              "predecessorDigestDiscrepancy":predecessor_discrepancy,
              "archiveH":physical_archive(n,source.parent,entry)}

with ThreadPoolExecutor(max_workers=5) as pool:
    entries=dict(pool.map(crosscheck,VERSIONS))
remaining={
 "DIFFUSE_BACKGROUND/1":"Verify independent diffuse-support geometry with a frozen truth, uncertainty, and native replay.",
 "DIFFUSE_BACKGROUND/2":"Separate additive background and physical gain on independent native data with detector calibration traceable across fields, and retain the held-out gain failure.",
 "DIFFUSE_BACKGROUND/3":"Replay edge and contaminated-sample cases natively on independent fields with a frozen reference and abstention bounds.",
 "PSF_PIXEL/1":"Replicate the Gaussian and Moffat comparisons natively with measurement uncertainty and pixel integration across sampling regimes.",
 "PSF_PIXEL/2":"Qualify ellipticity, orientation and phase jointly under a holdout independent of translation and exposure.",
 "PSF_PIXEL/3":"Validate chromatic and spatial PSF natively on separate fields and compare common angular support, with uncertainty.",
 "FILTER_COLOR/2":"Test nominal and perturbed measured detector/filter response curves over the required range, including night-specific transmission and sources beyond the XP overlap.",
 "FILTER_COLOR/3":"Replicate multiband PSF/aperture results natively on matched angular support and frozen independent bands.",
 "FILTER_COLOR/4":"Use independent fields and separated instrument/calibration factors, additional qualified exposures, and a native replay. Preserve the failed cross-field offset transfer."
}
axes={a["id"]:a for a in previous["axes"]}
need(set(remaining)<=set(axes),"Unknown axes")
for axis in axes.values():
    linked=[n for n,item in entries.items() if axis["id"] in item["partialAxes"]]
    if linked:
        need(axis["id"] in remaining,"Missing next proof "+axis["id"])
    axis["followupEvidenceVersions"]=linked
    if linked:
        axis["followupRemaining"]=remaining[axis["id"]]
need(sum(bool(a["followupEvidenceVersions"]) for a in axes.values())==len(remaining),"Missing follow-up")
owner_updates={
 "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":"Links the 29 verified increments to their criterion axes in the existing inventory.",
 "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":"Distinguishes offline empirical and synthetic results, archived detector products and unrun native checks.",
 "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":"Carries negative gain and cross-field transfer outcomes into the coverage record.",
 "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_06":"Correlates exact GitHub knowledge bytes and H archive SHA-256 per increment.",
 "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_02":"Verifies the 29 published scope records at their exact commits.",
 "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":"Links the published negative outcomes and controls in those scope records.",
 "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_07":"Compares repository knowledge bytes with local snapshots and verifies the H copies separately.",
 "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_09":"Links the 29 published increments back to axis-level remaining requirements."
}
criteria=previous["ownerCriteria"]
need(set(owner_updates)<={c["id"] for c in criteria},"Unknown Owner criterion")
for row in criteria:
    if row["id"] in owner_updates:
        row["followupPartial"]=owner_updates[row["id"]]
result={"schema":"BKL046_DECAM_CRITERIA_RECONCILIATION_V341","predecessorReconciliationSha256":PREV,
        "scopeCarriedForward":scope,"verifiedVersions":entries,"axes":list(axes.values()),
        "ownerCriteria":criteria,"scientificClosures":0,"historicalFullTransferVerified":False}
raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest(),len(entries),len(remaining),len(owner_updates))