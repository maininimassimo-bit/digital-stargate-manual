"""Join scoped results without promoting inherited criteria."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

here=Path(__file__).parent
repo=here.parent
settings=(here/"protocollo.json").read_bytes()
p=json.loads(settings)
digest=lambda raw:sha256(raw).hexdigest()

def gh(*args):
    return subprocess.run(["gh",*args],capture_output=True,check=True,timeout=25).stdout

def evidence(row):
    version,file,path,commit=row
    raw=(repo/file).read_bytes()
    remote="docs/project/"+path
    url=f"repos/{p['repository']}/contents/{remote}?ref={commit}"
    decoded=b64decode(b"".join(gh("api",url,"--jq",".content").split()),validate=True)
    assert raw==decoded,version
    return version,(json.loads(raw),{"commit":commit,"path":remote,"sha256":digest(raw),"bytes":len(raw)})

base=(repo/"BKL046-riconciliazione-evidenze-v479/matrice-v479.json").read_bytes()
assert digest(base)==p["baseLedgerSha256"]
ledger=json.loads(base)
families=ledger["families"]
owners=ledger["ownerCriteria"]
assert len(families)==7 and sum(len(f["axes"]) for f in families.values())==25
assert all(axis["open"] is True for family in families.values() for axis in family["axes"])
assert len(owners)==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in owners)
assert ledger["inheritedCoverage"]=={"requirements":4920,"criteria":14521,"scientificAxesOpen":25,
       "scientificFamiliesOpen":7,"scientificClosures":0,"ownerCriteriaOpen":19}
with ThreadPoolExecutor(max_workers=4) as pool:
    results=dict(pool.map(evidence,p["science"]+p["runtime"]))
records={k:v[0] for k,v in results.items()}
assert records["v510"]["summary"]["0-64"]["measured"]==0 and records["v511"]["sciencePixelsRead"] is False
assert records["v512"]["summary"]["0-64"]["measured"]==4 and records["v512"]["distinctSelectedPairs"]==2
assert records["v513"]["centerAndSupportUnchanged"] is True and records["v513"]["scientificClosure"] is False
assert records["v493"]["scmExitCode"]==0 and records["v493"]["dpapiVerified"] and records["v493"]["allR4WritesDenied"]
assert records["v504"]["filesVerified"]==804 and records["v504"]["securityDescriptorsVerified"]==866
assert records["v504"]["serviceStopped"] is True and records["v504"]["bootstrapOutputEmpty"] is True
assert records["v508"]["state"]=="ELEVATION_CANCELLED_BEFORE_SUPERVISOR" and records["v508"]["wrapperLogsPresent"]==0
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
reservation="4cbfc473-7bd6-4314-a58c-92728127a9e8"
active=digest((state/"active.json").read_bytes())
assert active==records["v504"]["r4ActiveSha256"]
assert digest((state/(reservation+"-acquired.json")).read_bytes())==active
assert digest((state/(reservation+"-original.json")).read_bytes())=="a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7"
assert not (state/(reservation+"-released.json")).exists()
pc=gh("pr","view","659","--repo",p["repository"],"--json","headRefOid")
current=json.loads(pc)["headRefOid"]
if current!=p["evidenceHead"]:
    comparison=f"repos/{p['repository']}/compare/{p['evidenceHead']}...{current}"
    assert gh("api",comparison,"--jq",".status").strip()==b"ahead"
visible=json.loads(gh("api","repos/"+p["privateCandidate"],"--jq","{private,visibility}"))
releases=json.loads(gh("api","repos/"+p["privateCandidate"]+"/releases","--jq","length"))
assert visible=={"private":True,"visibility":"private"} and releases==0
k=p["knowledge"]
capsule=repo/k["capsule"]
with capsule.open("rb") as f:
    assert file_digest(f,"sha256").hexdigest()==k["capsuleSha256"]
with ZipFile(capsule) as archived:
    member=archived.getinfo(k["member"])
    assert member.file_size==k["memberBytes"]
    with archived.open(member) as f:
        assert file_digest(f,"sha256").hexdigest()==k["memberSha256"]

report={
 "schema":"BKL046_EVIDENCE_RECONCILIATION_V514",
 "protocolSha256":digest(settings),"previousLedgerSha256":digest(base),"scopeCounts":ledger["inheritedCoverage"],
 "reopeningCommit":p["reopeningCommit"],"asOfPr659Head":p["evidenceHead"],
 "axes":[{"id":a["id"],"open":a["open"],"closureCriterion":a["closureCriterion"],
          "inheritedNextAction":a["inheritedNextAction"]} for family in families.values() for a in family["axes"]],
 "ownerCriteria":[{"id":o["id"],"status":o["status"],"nextVerification":o["nextVerification"],
                   "remaining":o["remaining"]} for o in owners],
 "additionalEvidence":{
    "DIFFUSE_BACKGROUND/2":{
       "scope":"Relative flat transfer, matched science exposure contrasts and synthetic gain sensitivity; no change to closure criteria.",
       "refs":[row[0] for row in p["science"]],"edgeFit":records["v512"]["summary"]["0-64"],
       "gainInjection":records["v513"]["summary"],"inheritedV476StillRequired":True,
       "remaining":"Independent detector and illumination calibration over measured levels, separation and signal recovery in a qualified native run."
    },
    "technicalMARS":{"refs":[row[0] for row in p["runtime"]],"commissioning":"OBSERVED",
       "bootstrapInstalled":"DEMAND_STOPPED","bootstrapStart":"ELEVATION_CANCELLED_BEFORE_SUPERVISOR",
       "r4ReservationRetained":reservation,"pixInsightAdmitted":False},
    "ownerScopeLinks":{
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":["v480","v509","v510","v512","v513"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":["v493","v504"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":["v510","v508","v512","v513"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_06":[row[0] for row in p["science"]+p["runtime"]]
    }
 },
 "delivery":{"historicalKnowledgeV1146LocalVerified":True,"finalKnowledgeDelivered":False,
             "candidatePrivate":True,"candidateReleaseCount":releases,"scopedRemoteFilesVerified":len(results),
             "mixedCapsuleAudienceAndDistributionScopeRequired":True},
 "remoteByteMatches":{k:v[1] for k,v in results.items()},"criteriaPromoted":0,"scientificClosures":0
}
with (here/sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,ensure_ascii=False)
    out.write("\n")
print(json.dumps({"scope":report["scopeCounts"],"remoteMatches":len(results),"historicalKnowledgeLocal":True,
                  "privateReleaseCount":releases,"r4Retained":True},sort_keys=True))