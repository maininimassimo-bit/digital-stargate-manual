"""Replay complete, retained and inconsistent evidence chains without opening R4."""
from copy import deepcopy
import json
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
ns = runpy.run_path(str(here/"riconcilia.py"))
encode,digest,reconcile,stamp = (ns[k] for k in ("encode","digest","reconcile","stamp"))
t0 = "2026-12-02T09:00:00+00:00"
time = stamp(t0)
op,res = "1"*32,"11111111-2222-4333-8444-555555555555"
authority = {"schema":"BKL046-BN-evidence-pins-v1","kind":"fixture","operation":op,
    "reservation":res,"coordinatorSha256":ns["COORDINATOR_SHA"],"currentSha256":ns["CURRENT_SHA"],
    "binderSha256":ns["BINDER_SHA"],"bindingSha256":"a"*64}
parent = {"pid":918,"creationFiletime":str(time+10_000_000)}
child = {"pid":919,"creationFiletime":str(time+20_000_000)}
acquired = {"protocol":ns["PROTOCOL"],"milestone":"BKL-046","operation":op,"reservation":res,
            "coordinatorPid":917,"startedUTC":t0}
doc = {
    "acquired.json":acquired,
    "original.json":{**parent,"creationFiletime":int(parent["creationFiletime"]),"callerPid":916},
    "win32.json":{"schema":"BKL046-BN-win32-readback-v1","kind":"fixture","operation":op,"reservation":res,
                  "originalParent":{**parent,"callerPid":916,"exitFiletime":str(time+40_000_000),"exitCode":0},
                  "pixinsight":{**child,"parentPid":918,"exeSha256":ns["EXE_SHA"],"build":1719,
                                "exitFiletime":str(time+30_000_000),"exitCode":0}},
    "bound-artifacts.json":{"schema":"BKL046-BN-bound-artifacts-v1","kind":"fixture","operation":op,
                           "reservation":res,"originalParent":parent,"pixinsight":child,"bindingSha256":"a"*64,
                           "completedCaseRecords":24,"completedMatrix":True,
                           "caseSha256":{str(k):digest(str(k).encode()) for k in range(24)}},
    "released.json":{**acquired,"parentExitCode":0,"releasedUTC":"2026-12-02T09:00:05+00:00"},
}

def execute(value):
    files = {k:encode(v) for k,v in value.items()}
    auth = {**authority,"files":{k:digest(v) for k,v in files.items()}}
    return reconcile(auth,files)

complete = execute(doc)
assert complete["status"]=="RELEASE_CHAIN_CONSISTENT"
pending = deepcopy(doc)
del pending["released.json"]
pending["win32.json"]["pixinsight"]["exitCode"] = 1
partial = pending["bound-artifacts.json"]
partial.update(completedCaseRecords=3,completedMatrix=False,caseSha256={k:partial["caseSha256"][k] for k in ("0","1","2")})
retained = execute(pending)
assert retained["status"]=="RELEASE_RECORD_ABSENT" and retained["completedCaseRecords"]==3
errors = {}

def reject(label,file,keys,value):
    candidate = deepcopy(doc)
    node = candidate[file]
    for k in keys[:-1]:
        node = node[k]
    node[keys[-1]] = value
    try:
        execute(candidate)
    except ValueError as exc:
        errors[label] = str(exc)
    else:
        raise ValueError(f"Undetected defect: {label}")

reject("borrowedRelease","released.json",["reservation"],"00000000-0000-4000-8000-000000000000")
reject("wrongParentCreation","original.json",["creationFiletime"],time+10_000_001)
reject("wrongChildParent","win32.json",["pixinsight","parentPid"],915)
reject("wrongExecutable","win32.json",["pixinsight","exeSha256"],"b"*64)
reject("releaseBeforeExit","released.json",["releasedUTC"],"2026-12-02T09:00:03+00:00")
reject("releaseAfterNonzeroAppExit","win32.json",["pixinsight","exitCode"],1)
reject("artifactsFromAnotherReservation","bound-artifacts.json",["reservation"],"00000000-0000-4000-8000-000000000000")
reject("mixedParentId","bound-artifacts.json",["originalParent","pid"],921)
files = {k:encode(v) for k,v in doc.items()}
auth = {**authority,"files":{k:digest(v) for k,v in files.items()}}
files["acquired.json"] += b"\n"
try:
    reconcile(auth,files)
except ValueError as err:
    errors["changedEvidenceBytes"] = str(err)
else:
    raise ValueError("Undetected digest defect")
print(json.dumps({"schema":"BKL046-BN-R4-evidence-check-selftest-v1","fixtureOnly":True,
                  "complete":complete["status"],"partial":retained["status"],"retainedCases":3,
                  "rejected":errors,"nativeCalls":0,"admissionRequested":False,"scientificClosures":0},
                 indent=2,sort_keys=True,allow_nan=False))
