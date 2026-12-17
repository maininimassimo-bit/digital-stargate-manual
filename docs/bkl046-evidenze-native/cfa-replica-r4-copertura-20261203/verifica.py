import base64
import ctypes as ct
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
import tempfile
from threading import Thread


PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
OPERATION = "BKL046_CFA_COVERAGE_DSG_SHARED_001"
REPLICA = """
import hashlib,sys
from pathlib import Path
code,state,pin=sys.argv[1:]
raw=Path(code).read_bytes()
if hashlib.sha256(raw).hexdigest()!=pin:
    raise ValueError("Frozen replica source changed")
scope={"__name__":"r4_replica"}
exec(compile(raw,code,"exec"),scope)
assert Path(state).resolve() != scope["STATE"].resolve()
sys.exit(scope["serve"]("BKL-046", "BKL046_CFA_COVERAGE_DSG_SHARED_001", state=Path(state)))
"""


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def birth(child):
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.GetProcessTimes.argtypes = [w.HANDLE] + [ct.POINTER(w.FILETIME)]*4
    kernel.GetProcessTimes.restype = w.BOOL
    times = [w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(child._handle), *(ct.byref(t) for t in times)):
        raise ct.WinError(ct.get_last_error())
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def exercise(replica, state, exit_code):
    messages = Queue()
    guard = subprocess.Popen([sys.executable,"-I","-S","-B","-c",REPLICA,str(replica),str(state),PIN],
                             stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    def forward():
        for line in guard.stdout:
            messages.put(line)
        messages.put(None)

    Thread(target=forward,daemon=True).start()

    def expect(status):
        line = messages.get(timeout=30)
        if line is None:
            raise RuntimeError(guard.stderr.read().decode(errors="replace")[-2000:])
        item = json.loads(line)
        if item.get("status") != status:
            raise ValueError(f"Expected {status}")
        return item

    def send(item):
        guard.stdin.write((json.dumps(item)+"\n").encode())
        guard.stdin.flush()

    peer = None
    try:
        reservation = expect("LEASE_READY")["reservation"]
        peer = subprocess.Popen([sys.executable,"-I","-S","-B","-c",
                                 f"import sys; sys.stdin.buffer.read(1); sys.exit({exit_code})"],
                                stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                creationflags=0x08000000)
        creation = birth(peer)
        send(dict(command="BIND_ORIGINAL",pid=peer.pid,creationFiletime=str(creation)))
        expected = dict(pid=peer.pid,callerPid=os.getpid(),creationFiletime=creation)
        response = expect("ORIGINAL_BOUND")
        assert response == dict(expected, status="ORIGINAL_BOUND", creationFiletime=str(creation))
        current = (state/"active.json").read_bytes()
        acquired = (state/(reservation+"-acquired.json")).read_bytes()
        original = (state/(reservation+"-original.json")).read_bytes()
        assert current == acquired and json.loads(original)==expected
        record = json.loads(current)
        assert record["operation"]==OPERATION and record["milestone"]=="BKL-046" and record["reservation"]==reservation
        peer.stdin.write(b"q")
        peer.stdin.flush()
        assert peer.wait(timeout=10)==exit_code and birth(peer)==creation
        send(dict(command="RELEASE"))
        if exit_code == 0:
            expect("LEASE_RELEASED")
        guard.stdin.close()
        guard_code = guard.wait(timeout=30)
        stderr = guard.stderr.read().decode(errors="replace")
        receipt = state/(reservation+"-released.json")
        if exit_code == 0:
            assert guard_code==0 and not (state/"active.json").exists()
            assert json.loads(receipt.read_bytes())["parentExitCode"] == 0
            released_pin = sha(receipt.read_bytes())
        else:
            assert guard_code!=0 and (state/"active.json").read_bytes()==current
            assert not receipt.exists() and "PARENT_FAILED_RESERVATION_RETAINED" in stderr
            released_pin = None
        assert (state/(reservation+"-acquired.json")).read_bytes()==acquired
        assert (state/(reservation+"-original.json")).read_bytes()==original
        return dict(reservation=reservation,ownProcess=expected,observedExit=exit_code,
                    guardianExit=guard_code,activeAtEnd=(state/"active.json").exists(),
                    acquiredSha256=sha(acquired),originalSha256=sha(original),releasedSha256=released_pin,
                    rawRecordsBase64={key:base64.b64encode(value).decode() for key,value in
                                      dict(acquired=acquired,original=original,
                                           released=receipt.read_bytes() if receipt.exists() else b"").items()})
    finally:
        if peer is not None:
            if not peer.stdin.closed:
                peer.stdin.close()
            peer.wait(timeout=10)
        if not guard.stdin.closed:
            guard.stdin.close()
        guard.wait(timeout=30)


def main():
    source, destination = map(Path,sys.argv[1:])
    raw = source.read_bytes()
    if sha(raw)!=PIN:
        raise ValueError("Installed coordinator changed")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        replica = root/"coordinator.py"
        replica.write_bytes(raw)
        rows = [exercise(replica,root/("state-"+str(code)),code) for code in (0,37)]
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(dict(host=os.environ["COMPUTERNAME"],schema="BKL046_CFA_R4_LAB_LIFECYCLE_V1",
                       coordinatorSha256=PIN,results=rows,productionRegistryAccessed=False,
                       productionAdmissionRequested=False,pixInsightStarted=False),out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
