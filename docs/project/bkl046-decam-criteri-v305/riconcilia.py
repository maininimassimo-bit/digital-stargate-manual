import base64
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys

ROOT=Path(__file__).parent
MAP=Path("O:/BKL046-mappa-chiusura-verificata-v1/riscontro.json")
CRITERIA=Path("O:/BKL046-criteri-matrice-v3/BKL-046-MATRICE-CRITERI-v3.json")
INDEX=Path("O:/BKL046-DECam-riconciliazione-v304/riscontro.json")
COMMIT="280f01c725134218f89ae6ba155d42cd9038ac61"
PATH="docs/project/bkl046-decam-riconciliazione-v304"
REPO="maininimassimo-bit/digital-stargate-manual"

def read(path, digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path}")
    return json.loads(raw)

def gh(path, pin):
    result=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/{PATH}/{path}?ref={COMMIT}"],timeout=25))
    payload=base64.b64decode(result["content"])
    if sha256(payload).hexdigest()!=pin:
        raise ValueError(f"Remote pin differs: {path}")
    return json.loads(payload)

map_pin="e6bcc0ef775a2c019fdaf8c06139eb3345245e368aa2b6caba6ddf1f8f3b8676"
criteria_pin="cea3e97fdff8e3518e72d98d1b714e01581185b75b03faece9c2d1efb513c7bf"
index_pin="d39a70f1cf6226856ebfd3aea600c6dd69d5b4c7fd857e8d4b46a1abd127f756"
knowledge_pin="d0316abf23d4b697c9b0bd82d059e041239b9077af231f7f2b7f58f199309dba"
broad=read(MAP,map_pin)
matrix=read(CRITERIA,criteria_pin)
index=read(INDEX,index_pin)
if index!=gh("riscontro.json",index_pin):
    raise ValueError("Index readback differs")
remote=gh("conoscenza-v304.json",knowledge_pin)
if remote["decam"]["verificationSha256"]!=index_pin or remote["decam"]["linkedVersions"]!=12:
    raise ValueError("v304 receipt does not bind index")
if set(index["versions"])!=set(map(str,range(292,304))):
    raise ValueError("Missing version chain")

axis_delta={
  "DIFFUSE_BACKGROUND/3": {
    "versions":[297,298,299,300,301,302,303],
    "verified":"Sensitivity of S12 aperture contrasts to background and centering, fixed real-pixel injections, failed weak-source abstention and an empirical limit that did not transfer.",
    "needed":"An independent field-edge protocol, known diffuse truth on fixed masks, and reproducible native measurements."
  },
  "FILTER_COLOR/1": {
    "versions":[292,294,295,296],
    "verified":"Gaia association, continuous XP coverage and external DECam r relative comparison with the mean focal-plane passband.",
    "needed":"Native channel mapping, admissible detector-specific measured passbands, common support and references spanning the required filters."
  },
  "FILTER_COLOR/4": {
    "versions":[294,295,296,297,299,301],
    "verified":"Single-band comparisons with real stellar spectra and field-dependent sensitivity. Same-CCD visit differencing excludes Gaia XP and per-CCD scalar gain as sufficient explanations of M83 drift.",
    "needed":"Independent matched multiband cases that separate chromatic source effects from background and instrumental differences."
  },
  "PSF_PIXEL/1": {
    "versions":[293,298,300,301],
    "verified":"Aperture and centering sensitivity plus two fixed Gaussian widths in real nearby pixels.",
    "needed":"Independent well-sampled and undersampled Gaussian and Moffat profiles with calibrated reference uncertainty and a native replay."
  }
}
criteria_delta={
  "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":"Links four axes to scoped evidence. The entire requirement corpus has not been newly reviewed.",
  "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":"Separates measured FITS, injected Gaussians and offline-only inference.",
  "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":"Preserves field disagreement, failed screening and rejected inference.",
  "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_06":"Pins the immutable per-version evidence chain and verified archival reports.",
  "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_02":"Verifies public protocols, code and reports for this increment range.",
  "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":"Verifies published negative outcomes and analysis decisions for the selected range.",
  "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_07":"Verifies published file readback for the selected range. Archives were verified on local storage.",
  "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_09":"Adds exact axis-to-evidence links with remaining conditions."
}
axes={a["id"]:a for a in broad["axes"]}
criteria={c["id"]:c for c in matrix["criteria"]}
if (len(axes),len(criteria),broad["requirements"],broad["literalCriteria"],broad["scientificFamilies"])!=(25,19,4920,14521,7):
    raise ValueError("Existing scope differs")
if any(a["scientificClosed"] for a in axes.values()) or any(c["status"]!="NOT_YET_SATISFIED" for c in criteria.values()):
    raise ValueError("Open status differs")
if not (axis_delta.keys()<=axes.keys() and criteria_delta.keys()<=criteria.keys()):
    raise ValueError("Unknown reconciliation IDs")
for delta in axis_delta.values():
    delta["references"]=[{k:index["versions"][str(n)][k] for k in ("commit","knowledgePath","verificationSha256","archiveSha256")}
                         for n in delta["versions"]]
report={"schema":"BKL046_DECAM_CRITERIA_RECONCILIATION_V1",
        "sourcePins":{"scope":map_pin,"criteria":criteria_pin,"index":index_pin,"knowledge":knowledge_pin,"commit":COMMIT},
        "scopeCarriedForward":{"requirements":4920,"literalCriteria":14521,"families":7,"axes":25,"ownerCriteria":19},
        "axes":[{"id":key,"title":axis["title"],"scientificClosed":axis["scientificClosed"],
                 "existingNextProof":axis["nextProof"],"decamContribution":axis_delta.get(key)} for key,axis in axes.items()],
        "ownerCriteria":[{"id":key,"criterion":row["criterion"],"status":row["status"],"existingRemaining":row["remaining"],
                         "decamContribution":criteria_delta.get(key)} for key,row in criteria.items()],
        "v571RemoteDeliveryVerified":False,"MARSNativeAdmissionInThisIncrement":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
