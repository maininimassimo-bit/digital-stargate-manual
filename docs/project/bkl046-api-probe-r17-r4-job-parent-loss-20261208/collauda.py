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
source, digest, scratch, operation, scenario = args[:-2]
state = Path(scratch).resolve(strict=True)
assert state.name=="state" and state.parent.name.startswith("DSG-custody-") and state.drive=="O:"
data = Path(source).read_bytes()
assert sha256(data).hexdigest()==digest
scope = {"__name__":"reviewed_coordinator_replica"}
exec(compile(data,source,"exec"),scope)
import threading,time
job = job_api["new_job"]()
job_lock = threading.Lock()
closed = False

def close_job_once():
    global closed
    with job_lock:
        if not closed:
            assert job_api["close"](job)
            closed=True

transfer = scope["transfer_launch_custody"]
original_class = scope["OriginalProcess"]

class ObservedParent(original_class):
    def __init__(self,*arguments):
        super().__init__(*arguments)
        expected=(self.identity["pid"],str(self.identity["creationFiletime"]))
        original_handle=self.handle

        def watch():
            assert api.process_identity(original_handle)==expected
            assert api.wait(original_handle,20000)==0
            assert api.process_identity(original_handle)==expected
            emit({"parentExitObserved":True})
            if scenario=="delay_close":
                limit=time.monotonic()+8
                barrier=state.parent/"allow_job_close"
                while not barrier.exists() and time.monotonic()<limit:
                    time.sleep(0.01)
                assert barrier.exists()
            close_job_once()
            emit({"jobClosed":True})

        self.watcher=threading.Thread(target=watch,daemon=True)
        self.watcher.start()

    def close(self):
        watcher=getattr(self,"watcher",None)
        if watcher is not None:
            watcher.join(timeout=3)
            assert not watcher.is_alive()
        super().close()

scope["OriginalProcess"]=ObservedParent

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
    close_job_once()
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
    operation = "8" * 32
    guardian = Actor(GUARDIAN,str(BASE["CANDIDATE"]),BASE["CANDIDATE_SHA"],str(state),operation,
                     scenario,job,JOB_PIN)
    parent = child = None
    try:
        ready = guardian.receive()
        need(ready["status"]=="LEASE_READY","Readiness")
        parent = Actor(PARENT,str(folder),job,JOB_PIN)
        original = parent.receive()
        guardian.send(dict(command="BIND_ORIGINAL",**original))
        bound = guardian.receive()
        need(bound["status"]=="ORIGINAL_BOUND" and bound["pid"]==original["pid"],"Guardian binding")
        records = inspect_records(api,state)
        need(len(records)==3,"Three original registry records")
        parent.send(dict(scope=dict(operation=operation,reservation=ready["reservation"],
                                    guardian=ready["guardian"],lock=ready["lock"]),handoff=bound["launchCustody"]))
        lock = state / "host.lock"
        parent.send({"start":True})
        created = parent.receive()
        need(created["assigned"] and created["suspended"] and not (folder/"ready").exists(),"Suspended witness")
        child = api.open_process(0x101000,False,created["original"][0])
        need(child and list(api.process_identity(child))==created["original"] and api.alive(child),"Child identity")
        parent.send({"surrender":True})
        need(parent.receive()=={"temporaryJobClosed":True},"Temporary handle remained open")
        resumed = scenario != "lost_suspended"
        if resumed:
            parent.send({"resume":True})
            need(parent.receive()=={"resumed":True,"reason":None},"Live resume")
            wait_ready(folder/"ready")
        need(not (folder/"effect").exists(),"Unexpected early effect")
        BASE["expect_busy"](api,lock)

        if scenario=="normal":
            (folder/"go").touch(exist_ok=False)
            parent.send({"observe":True})
            seen=parent.receive()
            need(seen["eligible"] and seen["original"]==created["original"],"Normal exit")
            parent.shutdown()
        else:
            parent.process.kill()
            need(parent.process.wait(timeout=5)!=0,"Original parent did not die")

        need(guardian.receive()=={"parentExitObserved":True},"Original parent handle did not signal")
        if scenario=="delay_close":
            need(api.alive(child),"Delayed close lost its witness")
            (folder/"go").touch(exist_ok=False)
            wait_ready(folder/"effect")
            (folder/"allow_job_close").touch(exist_ok=False)
        need(guardian.receive()=={"jobClosed":True},"Job closure not observed")
        if scenario not in {"normal","delay_close"}:
            (folder/"go").touch(exist_ok=False)
        need(api.wait(child,10000)==0 and list(api.process_identity(child))==created["original"],"Original child exit")
        effect = (folder/"effect").exists()
        need(effect is (scenario in {"normal","delay_close"}),"Unexpected witness result")
        need(guardian.process.poll() is None,"Guardian must still hold the lease")
        denials = BASE["rejects"](state,32)
        need(inspect_records(api,state)==records and not list(state.glob("*-released.json")),"Record integrity")
        guardian.process.stdin.close()
        need(guardian.process.wait(timeout=10)!=0,"EOF without release unexpectedly accepted")
        BASE["assert_free"](api,lock,tuple(ready["lock"]))
        return dict(parentExitObservedByOriginalHandle=True, jobClosedWhileGuardianAlive=True,
                    childResumed=resumed, childOriginalExitObserved=True, effectObserved=effect,
                    contendersWhileGuardianAlive=denials, retainedRecords=3, releaseReceiptAbsent=True)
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
    for scenario in ("normal","lost_suspended","lost_running","delay_close"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=scratch) as root:
            cases[scenario] = exercise(api,Path(root),scenario)
    result = dict(schema="BKL046_R17_PARENT_LOSS_GUARDIAN_JOB_WATCH_REPLICA_V1",cases=cases,
                  coordinatorSha256=BASE["CANDIDATE_SHA"],win32JobApiSha256=JOB_PIN,
                  canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
