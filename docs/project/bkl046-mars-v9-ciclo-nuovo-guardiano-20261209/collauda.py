"""Exercise the candidate R4 identity-bound lease on isolated NTFS state."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
from queue import Queue,Empty
import runpy
import subprocess
import sys
import tempfile
from threading import Thread

ROOT=Path(__file__).resolve().parent
SCRATCH=ROOT / "fixture-ntfs"
PIN="8236e2989a94d2b3ac20c02cbcb4e3e2c8b524e3db0f5d6dd9fb7dacb3c86f0b"
ARGV=[sys.executable,"-I","-S","-B","-u","-c"]
GUARDIAN=r"""
from hashlib import sha256
from pathlib import Path
import runpy,sys
source,pin,workspace,expected_current=sys.argv[1:]
assert sha256(Path(source).read_bytes()).hexdigest()==pin
state=Path(workspace).resolve(strict=True)
assert state.name=="state" and state.parent.parent.name=="fixture-ntfs"
assert state.parent.name.startswith("DSG-new-r4-") and state.drive=="C:"
guardian=runpy.run_path(source)
policy=guardian["pinned_registry_module"]("registry_binding.py")
identity=guardian["pinned_registry_module"]("identita.py")
binding=(state.parent/"fixture-policy.json").read_text(encoding="utf-8")
scope=policy["scope_from_binding"](binding,state,expected_current,guardian,identity["bound_state"])
raise SystemExit(guardian["serve"]("BKL-046","BKL046_MARS_ZTF_ORIENTATION_ONLY",state,guardian["scan_pixinsight"],registry_scope=scope))
"""
WITNESS=r"""
import sys,time
print("WITNESS_STARTED",flush=True)
assert sys.stdin.readline()=="exit\n"
print("WITNESS_EXIT",flush=True)
"""


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


@contextmanager
def process(command):
    child=subprocess.Popen([*ARGV,*command],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                           encoding="utf-8",text=True)
    try:
        yield child
    finally:
        if not child.stdin.closed:
            child.stdin.close()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=10)
        finally:
            child.stdout.close()
            child.stderr.close()


def receive(child):
    mailbox=Queue()
    Thread(target=lambda:mailbox.put(child.stdout.readline()),daemon=True).start()
    try:
        value=mailbox.get(timeout=60)
    except Empty as error:
        raise TimeoutError("Isolated guardian did not respond") from error
    require(bool(value),child.stderr.read() if not value and child.poll() is not None else "Missing child reply")
    return value


def send(child,payload):
    child.stdin.write(json.dumps(payload)+"\n")
    child.stdin.flush()


def creation_time(child):
    dll=ctypes.WinDLL("kernel32",use_last_error=True)
    dll.GetProcessTimes.argtypes=[w.HANDLE,*[ctypes.POINTER(w.FILETIME)]*4]
    dll.GetProcessTimes.restype=w.BOOL
    times=[w.FILETIME() for _ in range(4)]
    if not dll.GetProcessTimes(int(child._handle),*(ctypes.byref(value) for value in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    value=times[0]
    return (value.dwHighDateTime<<32)|value.dwLowDateTime


def exercise(scenario,state,installed,source,current_pin,scope):
    with process([GUARDIAN,str(source),PIN,str(state),current_pin]) as guardian:
        first=json.loads(receive(guardian))
        require(first["status"]=="LEASE_READY","Readiness")
        claim=first["reservation"]
        active=state/"active.json"
        original=state/(claim+"-original.json")
        released=state/(claim+"-released.json")
        require(json.loads(active.read_bytes())["milestone"]=="BKL-046","Milestone custody")
        arbitration=[]
        for other in ("BKL-049","BKL-051"):
            contender=installed["Lease"](other,"offline-contention",state,installed["scan_pixinsight"])
            try:
                contender.acquire(registry_scope=scope)
            except OSError as error:
                require(error.winerror==32,("Sharing failure",error.winerror))
                arbitration.append(other)
            else:
                contender.close_handle()
                raise RuntimeError("Cross-client claim accepted under an active lock")
        with process([WITNESS]) as witness:
            require(receive(witness).strip()=="WITNESS_STARTED","Original witness start")
            created=creation_time(witness)
            supplied=created+1 if scenario=="wrong_create" else created
            send(guardian,dict(command="BIND_ORIGINAL",pid=witness.pid,creationFiletime=str(supplied)))
            if scenario=="wrong_create":
                code=guardian.wait(timeout=30)
                failure=guardian.stderr.read()
                require(code!=0 and "LAUNCH_HANDLE_IDENTITY_MISMATCH" in failure and not original.exists(),
                        "Wrong creation identity accepted")
            else:
                bound=json.loads(receive(guardian))
                require(bound["status"]=="ORIGINAL_BOUND" and bound["pid"]==witness.pid and
                        bound["callerPid"]==guardian_caller() and bound["creationFiletime"]==str(created),
                        "Original binding mismatch")
                if scenario=="successful":
                    witness.stdin.write("exit\n")
                    witness.stdin.flush()
                    require(receive(witness).strip()=="WITNESS_EXIT" and witness.wait(timeout=10)==0,
                            "Original process did not exit zero")
                    send(guardian,dict(command="RELEASE"))
                    require(json.loads(receive(guardian))["status"]=="LEASE_RELEASED","Normal release")
                    require(guardian.wait(timeout=15)==0 and not active.exists() and released.is_file(),
                            "Both terminal records not confirmed")
                    record=json.loads(released.read_bytes())
                    require(record["reservation"]==claim and record["parentExitCode"]==0,"Receipt binding")
                else:
                    if scenario=="released_early":
                        send(guardian,dict(command="RELEASE"))
                    else:
                        guardian.stdin.close()
                    code=guardian.wait(timeout=30)
                    failure=guardian.stderr.read()
                    reason="ORIGINAL_PARENT_NOT_EXITED" if scenario=="released_early" else "GUARDIAN_INPUT_LOST_OR_OVERSIZE"
                    require(code!=0 and reason in failure,("Held disposition",failure.strip().splitlines()[-1]))
            if witness.poll() is None:
                witness.stdin.write("exit\n")
                witness.stdin.flush()
                require(witness.wait(timeout=10)==0,"Original next action inaccessible")
        released_ok=scenario=="successful"
        require(active.exists()!=released_ok and released.exists()==released_ok,"Unexpected durable state")
        return dict(activeRetained=active.exists(),releaseReceipt=released.exists(),
                    originalRecord=original.exists(),excludedClients=arbitration)


def guardian_caller():
    import os
    return os.getpid()


def prepare_fixture(state, guardian):
    bind = guardian["pinned_registry_module"]("registry_binding.py")
    identity = guardian["pinned_registry_module"]("identita.py")
    state.mkdir()
    (state / "host.lock").touch(exist_ok=False)
    archive = state.parent / "archive"
    archive.mkdir()
    api = guardian["WindowsFiles"]()
    chain, lock = bind["identity_fields"](api,state,guardian)
    with api.directory(archive) as handle:
        archive_id = api.identity(handle)
    def pair(value):
        return [str(value[0]), value[1].hex()]
    archive_observer = dict(protocol="DSG_R4_ARCHIVE_OBSERVER_V1",
                            stateIds=list(map(pair,chain)),lockId=pair(lock),archiveId=pair(archive_id))
    current = json.dumps(dict(archiveObserver=archive_observer, fixture=True), sort_keys=True).encode()
    (state.parent / "CURRENT.json").write_bytes(current)
    pin = sha256(current).hexdigest()
    raw = json.dumps(dict(protocol=bind["SCHEMA"],statePath=str(state),stateChain=list(map(pair,chain)),
                          lock=pair(lock),currentSha256=pin),sort_keys=True)
    (state.parent / "fixture-policy.json").write_text(raw,encoding="utf-8")
    return pin,bind["scope_from_binding"](raw,state,pin,guardian,identity["bound_state"])


def main(source,path):
    source = source.resolve(strict=True)
    require(source.drive == "C:" and sha256(source.read_bytes()).hexdigest() == PIN,"Reviewed replica digest")
    installed=runpy.run_path(str(source))
    require(installed["scan_pixinsight"]()==[],"Native scanner requires no PixInsight")
    require(SCRATCH.drive=="C:" and SCRATCH.parent==ROOT,"Fixture scope")
    SCRATCH.mkdir(exist_ok=True)
    cases={}
    for scenario in ("successful","wrong_create","released_early","lost_transport"):
        with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-new-r4-") as work:
            state=Path(work)/"state"
            current_pin,scope=prepare_fixture(state,installed)
            cases[scenario]=exercise(scenario,state,installed,source,current_pin,scope)
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-new-r4-") as work:
        state=Path(work)/"state"
        current_pin,_=prepare_fixture(state,installed)
        (state.parent/"CURRENT.json").write_text("{}",encoding="utf-8")
        with process([GUARDIAN,str(source),PIN,str(state),current_pin]) as guardian:
            require(guardian.wait(timeout=20)!=0 and "R4_REGISTRY_CURRENT_CHANGED" in guardian.stderr.read(),
                    "Altered CURRENT accepted")
            require(not (state/"active.json").exists(),"Unexpected lease after altered CURRENT")
    with path.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_BOUND_R4_WITNESS_REPLICA_V1",candidateGuardianSha256=PIN,
                       cases=cases,alteredCurrentRejectedBeforeClaim=True,realScanner=True,
                       realNtfsIdentity=True,registrySource="ISOLATED_FIXTURE",
                       canonicalStateFilesAccessed=0,nativeAdmissionRequested=False,
                       pixInsightStarted=False),out,indent=2)
        out.write("\n")

if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))


