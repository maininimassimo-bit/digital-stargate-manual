"""Exercise the reviewed R4 Lease on a replica of the MARS administrative outcome."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import json
import sys

report, replica_root, reviewed, recovery = map(Path,sys.argv[1:])
live=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
reservation="fe07f35f-ab77-430a-87b7-a529f2187768"
manifest_pin="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
archive_pin="05e568e96a4cbbc43a37747deedc5a2bbb2f5e9828217c199b90d3f5fc6f78a5"
record_pins={
    "active.json":"dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9",
    reservation+"-acquired.json":"dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9",
    reservation+"-original.json":"628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4",
}
disposition_pin="63335e9ce96bb6b98029b8f9d3e89e2e01f0fb3f78912e999cd6d25caffd179c"
disposition=reservation+"-administrative-disposition-LAB.json"
history=reservation+"-interrupted-active.json"
old_release=reservation+"-released.json"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Different pinned bytes: {path.name}")
    return raw


def capture():
    state=live/"state"
    return {name:digest(read(state/name,pin)) for name,pin in record_pins.items()}|(
        {"releasePresent":(state/old_release).exists()})


def new_file(path,raw):
    with path.open("xb") as f:
        f.write(raw)


original=capture()
if original["releasePresent"]:
    raise ValueError("This replica describes a retained case")
current=json.loads((live/"CURRENT.json").read_bytes())
if (current["manifestSha256"],current["reviewedGuardianSha256"])!=(manifest_pin,archive_pin):
    raise ValueError("Canonical CURRENT and laboratory scope differ")
manifest=json.loads(read(live/"MANIFEST-R4.json",manifest_pin))
wanted={Path(row["Path"]).name:row["Hash"].lower() for row in manifest}
source_reviewed={}
with ZipFile(BytesIO(read(reviewed,archive_pin))) as z:
    for name in ("coordinator.py","original-parent-adapter.cjs"):
        raw=read(live/name,wanted[name])
        if z.read("common/"+name)!=raw:
            raise ValueError("Installed runtime differs from reviewed ZIP member")
        source_reviewed[name]=raw
for role in ("ARB","RQ"):
    path=live/(role+"-R4.md")
    p=current["reviews"][path.name]
    val=json.loads(read(path,p["sha256"]))
    if val["role"]!=role or val["subjectSha256"]!=archive_pin or val["scientificAdmission"]!=False:
        raise ValueError("Wrong scope in installed approval")

receipt_raw=read(recovery/disposition,disposition_pin)
receipt=json.loads(receipt_raw)
proof_pin="fc295963ccbf30868ea08e0b14e7a2795190bdc8027cac03ae480fd1d07ff8d5"
read(recovery/"LAB-ONLY.json",proof_pin)
if (receipt["reservation"]!=reservation or receipt["history"]!=history or
    receipt["scope"]!="LAB_ONLY" or receipt["ordinaryRelease"] or
    receipt["proofSha256"]!=proof_pin or receipt["originalRecords"]!=record_pins):
    raise ValueError("Recovered laboratory snapshot differs")

# Every write stays below the named local replica root on the VM.
if replica_root.drive.upper()!="O:" or replica_root.parent!=Path("O:/") or not replica_root.name.startswith("BKL046-R4-handoff-replica-"):
    raise ValueError("A dedicated local replica root on O is required")
replica_root.mkdir()
if replica_root.resolve(strict=True)!=replica_root:
    raise ValueError("Unexpected replica redirection")
namespace={"__file__":str(live/"coordinator.py"),"__name__":"reviewed_R4_replica"}
exec(compile(source_reviewed["coordinator.py"],"R4-reviewed-replica","exec"),namespace)
Lease=namespace["Lease"]
scan_counts={"held":0,"after":0,"foreign":0}


def scan(name,rows=()):
    def observed():
        scan_counts[name]+=1
        return rows
    return observed


def seed(state,retained):
    state.mkdir()
    new_file(state/"host.lock",b"")
    for name,pin in record_pins.items():
        src=history if name=="active.json" else name
        leaf=name if retained else src
        new_file(state/leaf,read(recovery/src,pin))
    if not retained:
        new_file(state/disposition,receipt_raw)


def deny(candidate,error_type,exact):
    try:
        try:
            candidate.acquire()
        except error_type as err:
            if exact not in str(err):
                raise
            return
        raise ValueError("Unexpected acquisition")
    finally:
        candidate.close_handle()


retained=replica_root/"retained"
seed(retained,True)
deny(Lease("BKL-051","LAB_RETAINED_CONTROL",retained,scan("held")),RuntimeError,
     "UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY")
if scan_counts["held"] or any(digest((retained/name).read_bytes())!=pin for name,pin in record_pins.items()):
    raise ValueError("Retained reservation or pre-scan denial changed")
reconciled=replica_root/"reconciled"
seed(reconciled,False)
deny(Lease("BKL-051","LAB_FOREIGN_PROCESS_CONTROL",reconciled,scan("foreign",({"ProcessId":99},))),
     RuntimeError,"PIXINSIGHT_ALREADY_PRESENT_NO_ADOPTION")
if scan_counts["foreign"]!=1 or (reconciled/"active.json").exists():
    raise ValueError("Foreign-process denial altered the replica")

first=Lease("BKL-051","LAB_AFTER_ADMINISTRATIVE_DISPOSITION",reconciled,scan("after"))
try:
    first.acquire()
    denied=Lease("BKL-046","LAB_EXCLUSIVE_LOCK_CONTROL",reconciled,lambda:())
    deny(denied,OSError,"HOST_BUSY_OR_LOCK_UNAVAILABLE")
    new_reservation=first.record["reservation"]
    if new_reservation==reservation:
        raise ValueError("Historical reservation reused")
    first.release_after_exit(0)
    if not (reconciled/(new_reservation+"-released.json")).is_file():
        raise ValueError("Replica-only next release missing")
finally:
    first.close_handle()
if (reconciled/"active.json").exists() or (reconciled/old_release).exists() or capture()!=original:
    raise ValueError("Canonical state or old release invariant changed")
if digest((reconciled/disposition).read_bytes())!=disposition_pin or any(
    digest((reconciled/(history if name=="active.json" else name)).read_bytes())!=pin
    for name,pin in record_pins.items()
):
    raise ValueError("Original recovered replica records changed")

result=dict(schema="BKL046_R4_REVIEWED_LEASE_AFTER_MARS_LAB_DISPOSITION_V1",
    sameGuardianAndAdapterWithinReviewedArchive=True,reviewedArchiveSha256=archive_pin,
    installedManifestSha256=manifest_pin,labDispositionSha256=disposition_pin,
    retainedRefusedBeforeProcessScan=True,afterDispositionWithForeignProcessRefused=True,
    nextLeaseWithEmptyFixtureScannerAccepted=True,concurrentFixtureLeaseRefused=True,
    nextReplicaLeaseReleased=True,ordinaryReleaseForHistoricalReservationCreated=False,
    canonicalThreeRecordDigestsStable=True,nativeAdmissionRequested=False,PixInsightStarted=False)
with report.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True),file=f)
print(json.dumps(result))