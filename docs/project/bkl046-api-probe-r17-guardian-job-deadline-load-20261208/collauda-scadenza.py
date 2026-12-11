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
source, digest, scratch, operation, milliseconds = args[:-2]
state = Path(scratch).resolve(strict=True)
assert state.name=="state" and state.parent.name.startswith("DSG-custody-") and state.drive=="O:"
data = Path(source).read_bytes()
assert sha256(data).hexdigest()==digest
scope = {"__name__":"reviewed_coordinator_replica"}
exec(compile(data,source,"exec"),scope)
import threading,time
job = job_api["new_job"]()
transfer = scope["transfer_launch_custody"]
lease_class = scope["Lease"]
stop = threading.Event()
gate = threading.Lock()
expired = False
closed = False
deadline = None
monitor = None

def close_job():
    global closed
    if not closed:
        assert job_api["close"](job)
        closed=True

def watch_execution():
    global expired
    while True:
        left=deadline-time.perf_counter_ns()
        if left<=0:
            with gate:
                if stop.is_set():return
                expired=True
                close_job()
                emit(dict(deadlineExpired=True,jobClosed=True,delayNs=time.perf_counter_ns()-deadline))
                return
        if stop.wait(left/1e9):return

class GuardedLease(lease_class):
    def release_after_exit(self, code):
        with gate:
            if expired or (deadline is not None and time.perf_counter_ns()>=deadline):
                raise RuntimeError("R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION")
            super().release_after_exit(code)
            stop.set()

scope["Lease"]=GuardedLease

def transfer_with_temporary_job(lease, original):
    global deadline,monitor
    packet = transfer(lease,original)
    target=api.open_process(0x101040,False,original["pid"])
    if not target:
        raise OSError("Original parent unavailable")
    try:
        assert api.process_identity(target)==tuple(packet["parent"]) and api.alive(target)
        handle=api.duplicate_into(job,target,0x0005)  # JOB_OBJECT_ASSIGN_PROCESS | JOB_OBJECT_QUERY.
    finally:
        assert api.close_handle(target)
    assert deadline is None
    deadline=time.perf_counter_ns()+int(milliseconds)*1000000
    monitor=threading.Thread(target=watch_execution,daemon=True)
    monitor.start()
    return dict(originalHandoff=packet,temporaryJobHandle=str(handle),deadlineNs=deadline)

scope["transfer_launch_custody"]=transfer_with_temporary_job
try:
    raise SystemExit(scope["serve"]("BKL-051",operation,state,scope["scan_pixinsight"],share_launch_custody=True))
except RuntimeError as err:
    emit(dict(held=str(err)))
    raise SystemExit(51)
finally:
    stop.set()
    if monitor is not None:
        monitor.join(timeout=3)
        assert not monitor.is_alive()
    with gate:close_job()
'''

PARENT = LOAD_JOB + r'''
import time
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
    if time.perf_counter_ns()>=packet["deadlineNs"]:
        raise RuntimeError("R4_JOB_LOCAL_DEADLINE_REACHED")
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
          eligible=guardian_live and resumed and code==0 and time.perf_counter_ns()<packet["deadlineNs"]))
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



def run(api, folder, case):
    state=folder/"state"
    state.mkdir()
    operation="3"*32
    job=str(ROOT/"job_api.py")
    lifetime="4500" if case=="valid" else "2500"
    guardian=Actor(GUARDIAN,str(BASE["CANDIDATE"]),BASE["CANDIDATE_SHA"],str(state),operation,lifetime,job,JOB_PIN)
    parent=child=None
    try:
        ready=guardian.receive()
        parent=Actor(PARENT,str(folder),job,JOB_PIN)
        original=parent.receive()
        guardian.send(dict(command="BIND_ORIGINAL",**original))
        bound=guardian.receive()
        need(bound["status"]=="ORIGINAL_BOUND" and bound["pid"]==original["pid"],"Original binding")
        handoff=bound["launchCustody"]
        parent.send(dict(scope=dict(operation=operation,reservation=ready["reservation"],
                                    guardian=ready["guardian"],lock=ready["lock"]),handoff=handoff))
        records=inspect_records(api,state)
        need(len(records)==3,"Three original registry records")
        parent.send({"start":True})
        created=parent.receive()
        need(created["assigned"] and created["suspended"] and not (folder/"ready").exists(),"Suspended witness")
        child=api.open_process(0x101000,False,created["original"][0])
        need(child and list(api.process_identity(child))==created["original"] and api.alive(child),"Child identity")
        if case!="expired_before_surrender":
            parent.send({"surrender":True})
            need(parent.receive()=={"temporaryJobClosed":True},"Temporary handle remained open")
        resumed=case in {"valid","expired_while_running"}
        if resumed:
            parent.send({"resume":True})
            need(parent.receive()=={"resumed":True,"reason":None},"Unexpected initial deadline")
            wait_ready(folder/"ready")
        expired=case!="valid"
        delay_ns=None
        if expired:
            elapsed=guardian.receive()
            need(elapsed["deadlineExpired"] and elapsed["jobClosed"] and 0<=elapsed["delayNs"]<3000000000,
                 "Job was not closed at the observed bounded barrier")
            delay_ns=elapsed["delayNs"]
            if case=="expired_before_surrender":
                need(api.alive(child) and not (folder/"ready").exists(),"Child retained only while suspended")
                parent.send({"surrender":True})
                need(parent.receive()=={"temporaryJobClosed":True},"Temporary handle remained open after expiry")
            if not resumed:
                parent.send({"resume":True})
                need(parent.receive()=={"resumed":False,"reason":"R4_JOB_LOCAL_DEADLINE_REACHED"},"Late resume")
            need(api.wait(child,10000)==0,"Original child stayed alive after job closure")
        (folder/"go").touch(exist_ok=False)
        parent.send({"observe":True})
        observed=parent.receive()
        need(observed["original"]==created["original"] and api.wait(child,0)==0 and
             observed["eligible"] is (not expired) and (folder/"effect").exists() is (not expired),"Exit classification")
        parent.shutdown()
        guardian.send({"command":"RELEASE"})
        reply=guardian.receive()
        exit_status=guardian.process.wait(timeout=8)
        receipt_path=state/(ready["reservation"]+"-released.json")
        need(receipt_path.exists() is (not expired),"Wrong receipt existence")
        if expired:
            need(exit_status==51 and reply=={"held":"R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION"},
                 "Expired execution released its reservation")
            need(inspect_records(api,state)==records,"Original records changed")
            denials=BASE["rejects"](state,None)
        else:
            need(exit_status==0 and reply=={"status":"LEASE_RELEASED"} and not (state/"active.json").exists(),
                 "Normal R4 release failed")
            r=json.loads(receipt_path.read_bytes())
            need(r["reservation"]==ready["reservation"] and r["parentExitCode"]==0,"Normal receipt")
            denials=None
        return dict(expired=expired,resumedBeforeDeadline=resumed,effectObserved=not expired,
                    childExitCode=observed["exitCode"],sameOriginalExitObserved=True,
                    zeroParentExitWasConfirmed=True,releaseAcknowledged=not expired,
                    retainedOnExpiry=expired,contenderDenials=denials,observerDelayNs=delay_ns)
    finally:
        try:
            if parent:
                parent.cleanup()
        finally:
            guardian.cleanup()
            if child:
                api.close_handle(child)


def main():
    report,scratch=map(Path,sys.argv[1:])
    need(scratch.resolve().drive=="O:" and not report.exists(),"Use isolated O: scope")
    api=BASE["load_api"]()
    cases={}
    for mode in ("valid","expired_before_surrender","expired_suspended","expired_while_running"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=scratch) as root:
            cases[mode]=run(api,Path(root),mode)
    result=dict(schema="BKL046_R17_JOB_DEADLINE_REPLICA_V1",cases=cases,
        originalR4CoordinatorSha256=BASE["CANDIDATE_SHA"],budgetOrigin="BIND_ORIGINAL fixture transfer",
        trialDeadlineMilliseconds=2500,observerTestCeilingMilliseconds=3000,
        canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
