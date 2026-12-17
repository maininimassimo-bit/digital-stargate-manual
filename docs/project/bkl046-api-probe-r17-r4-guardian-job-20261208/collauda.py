"""Test a guardian-owned job combined with the exact R18 R2 lease handshake."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
BASE = runpy.run_path(str(ROOT / "banco-seconda-ammissione.py"))
Actor, need = BASE["Actor"], BASE["require"]
JOB_PIN = "b597c0d49dd213c405a7f379609bb29932538a4af71c6a2c472b1962cf0ff62e"

LOAD_JOB = r'''
source_job, job_pin = args[-2:]
raw = Path(source_job).read_bytes()
assert sha256(raw).hexdigest()==job_pin
job_api = {"__name__":"job_fixture"}
exec(compile(raw,source_job,"exec"),job_api)
api = LaunchHandles()
'''

GUARDIAN = LOAD_JOB + r'''
source, digest, scratch, operation = args[:-2]
state = Path(scratch).resolve(strict=True)
assert state.name=="state" and state.parent.name.startswith("DSG-custody-") and state.drive=="O:"
data = Path(source).read_bytes()
assert sha256(data).hexdigest()==digest
scope = {"__name__":"reviewed_coordinator_replica"}
exec(compile(data,source,"exec"),scope)
job = job_api["new_job"]()
transfer = scope["transfer_launch_custody"]

def transfer_with_temporary_job(lease, original):
    packet = transfer(lease,original)
    target=api.open_process(0x101040,False,original["pid"])
    if not target:
        raise OSError("Original parent unavailable")
    try:
        assert api.process_identity(target)==tuple(packet["parent"]) and api.alive(target)
        handle=api.duplicate_into(job,target,0x0005)  # JOB_OBJECT_ASSIGN_PROCESS | JOB_OBJECT_QUERY.
    finally:
        assert api.close_handle(target)
    return dict(originalHandoff=packet,temporaryJobHandle=str(handle))

scope["transfer_launch_custody"]=transfer_with_temporary_job
try:
    raise SystemExit(scope["serve"]("BKL-051",operation,state,scope["scan_pixinsight"],share_launch_custody=True))
finally:
    assert job_api["close"](job)
'''

PARENT = LOAD_JOB + r'''
folder = Path(args[0])
pid, birth = api.process_identity(api.current())
emit(dict(pid=pid,creationFiletime=birth))
arm=line()
scope=dict(arm["scope"],lock=tuple(arm["scope"]["lock"]),guardian=tuple(arm["scope"]["guardian"]))
packet=arm["handoff"]
ordinary=packet["originalHandoff"]
custody=OriginalLaunchCustody(ordinary,**scope)
temporary_job=int(packet["temporaryJobHandle"])
api.require_private(temporary_job)

witness = """
from pathlib import Path
import sys,time
root=Path(sys.argv[1])
(root/"ready").touch(exist_ok=False)
deadline=time.monotonic()+15
while not (root/"go").exists() and time.monotonic()<deadline: time.sleep(0.01)
if not (root/"go").exists():raise SystemExit(19)
(root/"effect").touch(exist_ok=False)
"""
assert line()=={"start":True}
custody.require_live()
info=job_api["spawn_suspended"](temporary_job,
        [sys.executable,"-I","-S","-B","-c",witness,str(folder)],str(folder))
identity=api.process_identity(info.process)
assert identity[0]==info.pid and api.alive(info.process)
assert job_api["member_is_bound"](info.process,temporary_job)
emit(dict(assigned=True,suspended=True,original=identity))
assert line()=={"surrender":True}
assert job_api["close"](temporary_job)
emit(dict(temporaryJobClosed=True))
assert line()=={"resume":True}
resumed=False
error=None
try:
    custody.require_live()
    assert job_api["resume"](info.thread)==1
    resumed=True
except RuntimeError as exc:
    error=str(exc)
emit(dict(resumed=resumed,reason=error))
assert line()=={"observe":True}
assert api.wait(info.process,10000)==0
code=job_api["code"](info.process)
guardian_live=False
try:
    custody.require_live()
    guardian_live=True
except RuntimeError:
    pass
emit(dict(original=api.process_identity(info.process),exitCode=code,guardianLive=guardian_live,
          eligible=guardian_live and resumed and code==0))
assert line()=={"exit":True}
assert job_api["close"](info.thread) and job_api["close"](info.process)
'''


def wait_ready(path):
    until = time.monotonic() + 8
    while not path.exists():
        need(time.monotonic() < until,"Witness did not reach barrier")
        time.sleep(0.02)


def inspect_records(api, state):
    data = {}
    for path in sorted(state.glob("*.json")):
        with api.reader(path) as (handle, stream):
            meta, content = api.snapshot(handle, stream)
            data[path.name] = (meta[0], sha256(content).hexdigest())
    return data


def exercise(api, folder, scenario):
    job = str(ROOT / "job_api.py")
    state = folder / "state"
    state.mkdir()
    operation = "9" * 32
    guardian = Actor(GUARDIAN,str(BASE["CANDIDATE"]),BASE["CANDIDATE_SHA"],str(state),operation,job,JOB_PIN)
    parent = child = None
    try:
        ready = guardian.receive()
        need(ready["status"] == "LEASE_READY","Readiness")
        parent = Actor(PARENT,str(folder),job,JOB_PIN)
        original = parent.receive()
        guardian.send(dict(command="BIND_ORIGINAL",**original))
        bound = guardian.receive()
        need(bound["status"] == "ORIGINAL_BOUND" and bound["pid"] == original["pid"],"Guardian binding")
        handoff = bound["launchCustody"]
        before = inspect_records(api,state)
        need(len(before) == 3,"Three original registry records")
        parent.send(dict(scope=dict(operation=operation,reservation=ready["reservation"],
                                    guardian=ready["guardian"],lock=ready["lock"]),handoff=handoff))
        lock = state / "host.lock"
        BASE["expect_busy"](api,lock)
        parent.send({"start":True})
        created = parent.receive()
        need(created["assigned"] and created["suspended"] and not (folder/"ready").exists(),"Suspended witness")
        child = api.open_process(0x101000,False,created["original"][0])
        need(child and list(api.process_identity(child)) == created["original"] and api.alive(child),"Child identity")

        def crash_guardian():
            guardian.process.kill()
            need(guardian.process.wait(timeout=5) != 0,"No guardian exit observed")
            BASE["expect_busy"](api,lock)

        child_stayed_suspended = None
        if scenario == "lost_before_surrender":
            crash_guardian()
            child_stayed_suspended = api.alive(child) and not (folder/"ready").exists()
            need(child_stayed_suspended,"Temporary handle test must observe suspended child")
        parent.send({"surrender":True})
        need(parent.receive()=={"temporaryJobClosed":True},"Temporary handle remained open")
        if scenario == "lost_before_resume":
            crash_guardian()
        parent.send({"resume":True})
        resumed = parent.receive()
        if scenario in {"lost_before_surrender","lost_before_resume"}:
            need(resumed=={"resumed":False,"reason":"R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"},
                 "Resumed after loss")
        else:
            need(resumed=={"resumed":True,"reason":None},"Live resume")
            wait_ready(folder/"ready")
            need(api.alive(child) and not (folder/"effect").exists(),"Pre-effect control")
            if scenario == "lost_before_effect":
                crash_guardian()
            (folder/"go").touch(exist_ok=False)

        parent.send({"observe":True})
        seen = parent.receive()
        valid = scenario == "live"
        need(seen["original"] == created["original"] and api.wait(child,0) == 0,"Original child exit")
        need(seen["eligible"] is valid and seen["guardianLive"] is valid and
             (folder/"effect").exists() is valid,"Lost custody must stay ineligible")
        parent.shutdown()
        if not valid:
            BASE["assert_free"](api,lock,tuple(ready["lock"]))
            denials = BASE["rejects"](state,None)
        else:
            BASE["expect_busy"](api,lock)
            denials = BASE["rejects"](state,32)
        need(inspect_records(api,state) == before and not list(state.glob("*-released.json")),"Record integrity")
        return dict(temporaryHandleClosedBeforeResume=True, originalExitObserved=True,
                    childStayedSuspendedWhileTemporaryHandleOpen=child_stayed_suspended,
                    resumed=resumed["resumed"], effectObserved=valid, exitCode=seen["exitCode"],
                    normalExitEligible=seen["eligible"], contenderDenials=denials, retainedRecords=3)
    finally:
        try:
            if parent:
                parent.cleanup()
        finally:
            guardian.cleanup()
            if child:
                api.close_handle(child)


def main():
    report,scratch = map(Path,sys.argv[1:])
    need(scratch.resolve().drive=="O:" and not report.exists(),"Use fresh O: scope")
    api = BASE["load_api"]()
    cases = {}
    for scenario in ("live","lost_before_surrender","lost_before_resume","lost_before_effect"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=scratch) as root:
            cases[scenario] = exercise(api,Path(root),scenario)
    result = dict(schema="BKL046_R17_REAL_R4_GUARDIAN_JOB_HANDOFF_REPLICA_V1",cases=cases,
                  coordinatorSha256=BASE["CANDIDATE_SHA"],win32JobApiSha256=JOB_PIN,
                  canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
