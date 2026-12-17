"""Exercise Windows sharing exclusion across concurrent issuer requests and guard loss."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
GUARD=ROOT/"custode-fixture.py"
GUARD_PIN="054712fe5b0c80e639dd2cd6f4ea2b1061b096d3d3e36a0eb09e22752392c796"
CODE=GUARD.read_bytes()
assert sha256(CODE).hexdigest()==GUARD_PIN
imported={"__name__":"test_helper","__file__":str(GUARD)}
exec(compile(CODE,str(GUARD),"exec"),imported)
node,exact,read_pin=(imported[name] for name in ("NODE","exact","pin"))
source=exact(ROOT/"firmatario-fixture.cjs",imported["WORKER_PIN"]).decode("ascii")

dll=ct.WinDLL("kernel32",use_last_error=True)
open_process=dll.OpenProcess
open_process.argtypes=[w.DWORD,w.BOOL,w.DWORD]
open_process.restype=w.HANDLE
wait=dll.WaitForSingleObject
wait.argtypes=[w.HANDLE,w.DWORD]
wait.restype=w.DWORD
close=dll.CloseHandle
close.argtypes=[w.HANDLE]
close.restype=w.BOOL


def until(read,seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            return read()
        except (FileNotFoundError,json.JSONDecodeError):
            time.sleep(.025)
    raise TimeoutError("Fixture handshake deadline")


def exercise(inheritance,kill_guard):
    with tempfile.TemporaryDirectory(prefix="replica-",dir=ROOT) as folder:
        root=Path(folder).resolve()
        assert root.parent==ROOT
        for role in ("arb","rq"):
            (root/role).mkdir()
        (root/"arb.lock").touch(exist_ok=False)
        identity=read_pin(root)
        subprocess.run([str(node),"-e",source,"prepare",str(root)],check=True,timeout=10)
        def args(mode):
            return [sys.executable,"-I","-S","-B","-c",CODE.decode(),mode,str(root),*identity,inheritance]
        # The verified source can be executed in memory with its original __file__ context.
        def pinned_args(mode):
            prefix=f"__file__={str(GUARD)!r}\n"
            launch=args(mode)
            launch[5]=prefix+launch[5]
            return launch
        worker=None
        with (root/"guard.log").open("xb") as log:
            guard=subprocess.Popen(pinned_args("held"),stdout=log,stderr=log)
            try:
                ready=until(lambda:json.loads((root/"ready.json").read_bytes()),8)
                worker=open_process(0x101000,False,ready["pid"])
                if not worker:
                    raise ct.WinError(ct.get_last_error())
                assert wait(worker,0)==258

                def contender():
                    child=subprocess.run(pinned_args("issue"),capture_output=True,check=True,timeout=10)
                    return json.loads(child.stdout)
                first=contender()
                assert first=={"status":"BUSY","win32":32}
                assert len((root/"invocations.log").read_text().splitlines())==1
                if kill_guard:
                    guard.kill()
                    guard.wait(timeout=5)
                    assert wait(worker,0)==258
                    after=contender()
                    if inheritance=="inherit":
                        assert after=={"status":"BUSY","win32":32}
                    else:
                        assert after["status"]=="PUBLISHED"
                else:
                    after=None
                (root/"continue").touch(exist_ok=False)
                final=until(lambda:json.loads((root/"published.json").read_bytes()),5)
                assert wait(worker,5000)==0
                guard.wait(timeout=5)
                assert final["status"]==("EXISTING" if inheritance=="omit" else "PUBLISHED")
                receipt=root/"arb"/(final["batchSha256"]+".json")
                assert sha256(receipt.read_bytes()).hexdigest()==final["receiptSha256"]
                saved=receipt.read_bytes()
                repeat=contender()
                assert repeat["status"]=="EXISTING" and receipt.read_bytes()==saved
                calls=len((root/"invocations.log").read_text().splitlines())
                assert calls==(2 if inheritance=="omit" else 1)
                assert read_pin(root)==identity
                return dict(guardInterrupted=kill_guard,lockInherited=inheritance=="inherit",
                            simultaneousRequest=first["status"],
                            afterGuardLoss=after["status"] if after else None,
                            signingInvocations=calls,originalWorkerResult=final["status"],
                            intactReceiptExists=True,sequentialRetry=repeat["status"],
                            identicalLockReopened=True)
            finally:
                if not (root/"continue").exists():
                    (root/"continue").touch(exist_ok=False)
                if worker:
                    wait(worker,15500)
                    close(worker)
                if guard.poll() is None:
                    try:
                        guard.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        guard.kill()
                        guard.wait(timeout=5)


if __name__=="__main__":
    print(json.dumps({"schema":"BKL046_R18_R2_ISSUER_WINDOWS_SHARE_LOCK_FIXTURE_V1",
                      "cases":[exercise("inherit",False),exercise("inherit",True),exercise("omit",True)],
                      "role":"ARB","ephemeralKeysOnly":True,"productionQualified":False,
                      "canonicalRegistryAccessed":False,"admissionRequested":False,"pixInsightStarted":False},
                      sort_keys=True,indent=2))