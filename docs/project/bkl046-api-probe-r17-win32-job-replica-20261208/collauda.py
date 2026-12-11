"""Check the exact R4 replica lease together with native creation-time job binding."""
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

CARRIER = r'''
coordinator,digest,folder,job_source,job_digest = args
candidate = Path(coordinator).read_bytes()
assert sha256(candidate).hexdigest()==digest
folder = Path(folder).resolve(strict=True)
assert folder.drive=="O:" and folder.name.startswith("DSG-custody-")
scope={"__name__":"coordinator_replica"}
exec(compile(candidate,coordinator,"exec"),scope)
job_raw=Path(job_source).read_bytes()
assert sha256(job_raw).hexdigest()==job_digest
job_api={"__name__":"job_fixture"}
exec(compile(job_raw,job_source,"exec"),job_api)
lease=scope["Lease"]("BKL-051", "job-launch-fixture", folder/"state", checked_release=True).acquire()
api=LaunchHandles()
job=job_api["new_job"]()
emit({"armed":True,"lock":list(api.lock_identity(lease.handle)),
      "reservation":lease.record["reservation"]})
assert line()=={"start":True}
script="""
from pathlib import Path
import sys,time
root=Path(sys.argv[1])
(root/"ready").touch(exist_ok=False)
deadline=time.monotonic()+15
while not (root/"go").exists() and time.monotonic()<deadline:
    time.sleep(0.01)
if not (root/"go").exists():raise SystemExit(19)
(root/"effect").touch(exist_ok=False)
"""
child=job_api["spawn_suspended"](job,[sys.executable,"-I","-S","-B","-c",script,str(folder)],str(folder))
identity=api.process_identity(child.process)
assert identity[0]==child.pid and api.alive(child.process) and job_api["member_is_bound"](child.process,job)
emit({"original":list(identity),"assigned":True,"suspended":True})
assert line()=={"resume":True}
assert job_api["resume"](child.thread)==1
emit({"resumed":True})
assert line()=={"observe":True}
assert api.wait(child.process,10000)==0
emit({"original":list(api.process_identity(child.process)),"exitCode":job_api["code"](child.process)})
assert line()=={"exit":True}
assert job_api["close"](child.thread)
assert job_api["close"](child.process)
assert job_api["close"](job)
lease.close_handle()
'''


def wait_ready(path):
    until = time.monotonic() + 8
    while not path.exists():
        need(time.monotonic() < until, "Witness did not reach no-effect barrier")
        time.sleep(0.02)


def inspect_records(api, root):
    rows = {}
    for path in sorted(root.glob("*.json")):
        with api.reader(path) as (handle, stream):
            identity, data = api.snapshot(handle, stream)
            rows[path.name] = (identity[0], sha256(data).hexdigest())
    return rows


def exercise(api, folder, case, module):
    state = folder / "state"
    state.mkdir()
    actor = Actor(CARRIER, str(BASE["CANDIDATE"]), BASE["CANDIDATE_SHA"], str(folder), str(module),
                  sha256(module.read_bytes()).hexdigest())
    child = None
    try:
        ready = actor.receive()
        need(ready["armed"], "Initial guard")
        lock = state / "host.lock"
        BASE["expect_busy"](api, lock)
        records = inspect_records(api, state)
        need(set(records) == {"active.json", ready["reservation"]+"-acquired.json"}, "Replica roster")

        def crash():
            actor.process.kill()
            need(actor.process.wait(timeout=5) != 0, "Original carrier did not exit")

        if case == "before_create":
            crash()
            need(not (folder / "ready").exists(), "Witness unexpectedly ran")
            result = dict(assigned=False, resumed=False, effect=False)
        else:
            actor.send({"start":True})
            created = actor.receive()
            need(created["assigned"] and created["suspended"] and not (folder / "ready").exists(),
                 "Not assigned before resume")
            child = api.open_process(0x101000, False, created["original"][0])
            need(child and list(api.process_identity(child)) == created["original"] and api.alive(child),
                 "Original process handle mismatch")
            if case == "before_resume":
                crash()
                need(api.wait(child, 10000) == 0 and not (folder / "ready").exists(), "Suspended child did not die")
                result = dict(assigned=True,resumed=False,effect=False,originalExitObserved=True)
            else:
                actor.send({"resume":True})
                need(actor.receive() == {"resumed":True}, "Resume not confirmed")
                wait_ready(folder / "ready")
                need(api.alive(child) and not (folder / "effect").exists(), "Witness barrier violated")
                if case == "before_effect":
                    crash()
                    # Open the barrier as soon as the carrier is observed exited, before waiting for the child.
                    (folder / "go").touch(exist_ok=False)
                    need(api.wait(child, 10000) == 0 and not (folder / "effect").exists(), "Witness outlived its job")
                    result = dict(assigned=True,resumed=True,effect=False,originalExitObserved=True)
                else:
                    BASE["expect_busy"](api, lock)
                    (folder / "go").touch(exist_ok=False)
                    actor.send({"observe":True})
                    need(actor.receive() == {"original":created["original"],"exitCode":0} and
                         api.wait(child, 0) == 0 and (folder / "effect").exists(), "Live control failed")
                    actor.shutdown()
                    result = dict(assigned=True,resumed=True,effect=True,originalExitObserved=True)
            need(list(api.process_identity(child)) == created["original"], "Handle no longer identifies original")
        BASE["assert_free"](api, lock, tuple(ready["lock"]))
        need(inspect_records(api,state) == records and not list(state.glob("*-released.json")), "State changed")
        result["retainedReplicaRecords"] = len(records)
        if case != "valid":
            result["competingRequests"] = BASE["rejects"](state,None)
        return result
    finally:
        try:
            actor.cleanup()
        finally:
            if child:
                api.close_handle(child)


def main():
    report, scratch = map(Path, sys.argv[1:])
    scratch = scratch.resolve(strict=True)
    need(scratch.drive == "O:" and not report.exists(), "Use a fresh isolated O: scope")
    api = BASE["load_api"]()
    module = ROOT / "job_api.py"
    cases = {}
    for name in ("valid", "before_create", "before_resume", "before_effect"):
        count = 8 if name == "before_effect" else 1
        observations = []
        for _ in range(count):
            with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=scratch) as work:
                observations.append(exercise(api,Path(work),name,module))
        need(all(row == observations[0] for row in observations), "Repetitions disagree")
        cases[name] = dict(repeats=count,**observations[0])
    result = dict(schema="BKL046_R17_WIN32_JOB_OBJECT_REPLICA_V1", cases=cases,
                  coordinatorSha256=BASE["CANDIDATE_SHA"], jobApiSha256=sha256(module.read_bytes()).hexdigest(),
                  canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x", encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
