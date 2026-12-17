"""Read-only canonical R4 readiness for the dedicated data-free PJSR operation."""
from datetime import datetime, timezone
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import shutil
from socket import gethostname
import stat
import sys
import types
from uuid import UUID

HERE=Path(__file__).parent
PLAN=HERE.parent/"BKL046-MARS-PJSR-testimone-v351/piano.json"
R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
STATE=R4/"state"
OPERATION="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
RESERVATION="4cbfc473-7bd6-4314-a58c-92728127a9e8"
PINS={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
    "ARB-R4.md":"2b606209643ceba56301bdbab9b6c259108a4eaa7d746355b59a6e936a148917",
    "RQ-R4.md":"d22a9eae87e9ed19284b2dc867c5b5012b428f2457c71478c3c94da5ea818abb",
}
PI=Path("C:/Program Files/PixInsight/bin/PixInsight.exe")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def item_identity(item):
    need(stat.S_ISREG(item.st_mode) and item.st_nlink==1 and
         not item.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"PJSR_PREFLIGHT_FILE_TYPE")
    return item.st_dev,item.st_ino,item.st_size,item.st_mtime_ns,item.st_birthtime_ns


def read_checked(path, max_size=65536):
    before=item_identity(path.lstat())
    need(0<before[2]<=max_size,"PJSR_PREFLIGHT_FILE_SIZE")
    with path.open("rb") as file:
        need(before==item_identity(os.fstat(file.fileno())),"PJSR_PREFLIGHT_FILE_ID")
        raw=file.read(max_size+1)
        need(len(raw)==before[2] and before==item_identity(os.fstat(file.fileno()))==
             item_identity(path.lstat()),"PJSR_PREFLIGHT_FILE_DRIFT")
        return raw


def verify_current(current):
    need(current["protocol"]=="DSG_PI_COMMON_COORDINATION_R4" and
         current["identityProtocol"]=="DSG_PARENT_IDENTITY_FD3_V2" and
         current["scope"]=="VERSIONED_COMMON_GUARDIAN" and
         Path(current["root"])==R4 and Path(current["sharedState"])==STATE and
         Path(current["manifest"])==R4/"MANIFEST-R4.json" and
         current["manifestSha256"]==PINS["MANIFEST-R4.json"] and
         "BKL-046" in current["participants"],"PJSR_PREFLIGHT_CURRENT_SCOPE")


def canonical_candidate():
    need(gethostname().upper()=="DSG-SHARED","PJSR_PREFLIGHT_HOST")
    blobs={name:read_checked(R4/name) for name in PINS}
    for name,pin in PINS.items():
        need(sha256(blobs[name]).hexdigest()==pin,"PJSR_PREFLIGHT_PIN:"+name)
    current=json.loads(blobs["CURRENT.json"])
    verify_current(current)
    for name in ("ARB-R4.md","RQ-R4.md"):
        review=json.loads(blobs[name])
        ref=current["reviews"][name]
        need(review["scientificAdmission"] is False and review["decision"]=="APPROVED" and
             review["subjectSha256"]==current["reviewedGuardianSha256"] and
             review["identityProtocol"]==current["identityProtocol"] and
             review["scope"]==current["scope"] and review["role"]==name.split("-")[0] and
             ref["sha256"]==PINS[name] and ref["result"]=="APPROVED" and Path(ref["path"])==R4/name,
             "PJSR_PREFLIGHT_REVIEW_SCOPE")
    plan=read_checked(PLAN)
    plan_pin=sha256(plan).hexdigest()
    need(plan_pin=="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84",
         "PJSR_PREFLIGHT_PLAN_PIN")
    body=json.loads(plan)
    need(body["operation"]==OPERATION and body["scientificInputs"]==[] and
         body["r4ManifestSha256"]==PINS["MANIFEST-R4.json"] and
         body["r4CurrentSha256"]==PINS["CURRENT.json"],"PJSR_PREFLIGHT_PLAN_SCOPE")
    with PI.open("rb") as file:
        need(file_digest(file,"sha256").hexdigest()==body["imageSha256"],"PJSR_PREFLIGHT_IMAGE_PIN")
    return blobs["coordinator.py"],[sys.executable,"-I","-S","-B",str(R4/"coordinator.py"),
                    "--milestone","BKL-046","--operation",OPERATION,"--guardian","--identity-v2"],plan_pin


def record(path):
    try:
        return read_checked(path,8192)
    except FileNotFoundError:
        return None


def state_status():
    names=("active.json",RESERVATION+"-acquired.json",RESERVATION+"-original.json",
           RESERVATION+"-administrative-disposition.json",RESERVATION+"-released.json")
    first={name:record(STATE/name) for name in names}
    need(first=={name:record(STATE/name) for name in names},"PJSR_PREFLIGHT_STATE_DRIFT")
    active=first["active.json"]
    pins={name:sha256(raw).hexdigest() for name,raw in first.items() if raw is not None}
    if active is not None:
        row=json.loads(active)
        value=row["reservation"]
        need(str(UUID(value))==value and row["protocol"]=="DSG_PI_SERIAL_V1","PJSR_PREFLIGHT_ACTIVE_SCOPE")
    return {"activeReservation":None if active is None else value,"recordHashes":pins,
            "historicalDispositionPresent":first[names[3]] is not None,
            "historicalOrdinaryReleasePresent":first[names[4]] is not None}


def memory():
    home=HERE.parent/"BKL046-Stream34-candidata-local-v11"
    paths={"weighted_native_memory_budget_h_v1":"ae3eb2c069a0fe383d8e1c0226de969ff05999247cbe32c9b1d2d74b397910df",
           "native_stream_host_memory_preflight_h_v1":"952317ec8482193104dd566fb4417e0ab5d574d4e63dc8803f5f04fbd332a1d1"}
    for name,pin in paths.items():
        file=home/(name+".py")
        raw=read_checked(file,1048576)
        need(sha256(raw).hexdigest()==pin,"PJSR_PREFLIGHT_MEMORY_SOURCE")
        module=types.ModuleType(name)
        module.__file__=str(file)
        sys.modules[name]=module
        exec(compile(raw,str(file),"exec"),module.__dict__)
    try:
        return module.require_host_reserves("OPERATOR_BEFORE_CUSTODIAN")
    except module.MemoryReserveUnavailable as exc:
        return exc.snapshot


def observe_processes(coordinator_source):
    # Execute the pinned snapshot logic without handing the interpreter a mutable file path.
    namespace={"__file__":str(R4/"coordinator.py"),"__name__":"r4_preflight"}
    module=types.ModuleType(namespace["__name__"])
    module.__dict__.update(namespace)
    sys.modules[module.__name__]=module
    exec(compile(coordinator_source,namespace["__file__"],"exec"),module.__dict__)
    found=module.validated(module.toolhelp(),module.wts())
    return {"validatedProcessCount":len(found),
            "pixInsightCount":sum(1 for row in found.values() if
                                  any(isinstance(v,str) and Path(v).name.lower()=="pixinsight.exe" for v in row))}


def inspect():
    state_before=state_status()
    code,command,plan_pin=canonical_candidate()
    processes=observe_processes(code)
    reserves=memory()
    after=state_status()
    need(state_before==after,"PJSR_PREFLIGHT_STATE_DRIFT")
    blockers=list(reserves["budgetReasons"])
    if after["activeReservation"] is not None:
        blockers.append("R4_ACTIVE_RESERVATION_PRESENT")
    if processes["pixInsightCount"]:
        blockers.append("PIXINSIGHT_PROCESS_PRESENT")
    return {"schema":"BKL046_MARS_PJSR_CANONICAL_PREFLIGHT_V1",
            "observedAtUtc":datetime.now(timezone.utc).isoformat(),"operation":OPERATION,
            "planSha256":plan_pin,"preflightBlockers":blockers,"memory":reserves,
            "freeBytes":{letter:shutil.disk_usage(letter+":/").free for letter in ("C","K","O")},
            **after,**processes,"guardianCandidateArgs":command,"admissionRequested":False,"pixInsightStarted":False}
