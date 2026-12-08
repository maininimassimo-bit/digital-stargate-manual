"""Prove the candidate handles the original-process protocol on an isolated registry."""
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).parent
CANDIDATE_SHA256 = "d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df"
REAL_GUARDIAN = """
from hashlib import sha256
from pathlib import Path
import sys
p, pin, state, operation, milestone = sys.argv[1:]
raw = Path(p).read_bytes()
assert sha256(raw).hexdigest() == pin
scope = {"__name__": "candidate"}
exec(compile(raw,p,"exec"),scope)
marker = Path(state).resolve(strict=True)
assert marker.name == "state" and marker.parent.name.startswith("DSG-release-")
raise SystemExit(scope["serve"](milestone,operation,marker))
"""
REAL_PARENT = """
import ctypes
from ctypes import wintypes as w
import json
import os
import sys
k=ctypes.WinDLL("kernel32",use_last_error=True)
k.GetCurrentProcess.restype=w.HANDLE
k.GetProcessTimes.argtypes=[w.HANDLE,*([ctypes.POINTER(w.FILETIME)]*4)]
k.GetProcessTimes.restype=w.BOOL
t=[w.FILETIME() for _ in range(4)]
if not k.GetProcessTimes(k.GetCurrentProcess(),*(ctypes.byref(x) for x in t)):
    raise ctypes.WinError(ctypes.get_last_error())
creation=(t[0].dwHighDateTime<<32)|t[0].dwLowDateTime
print(json.dumps(dict(pid=os.getpid(),creationFiletime=str(creation))),flush=True)
raise SystemExit(0 if sys.stdin.buffer.readline()==b"exit\\n" else 37)
"""


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


class Process:
    def __init__(self, code, arguments=()):
        self.child = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", code, *arguments],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.messages = queue.Queue()
        self.errors = bytearray()

        def read_output():
            for line in self.child.stdout:
                self.messages.put(line)
            self.messages.put(None)

        def read_errors():
            self.errors.extend(self.child.stderr.read())

        self.output_thread = threading.Thread(target=read_output, daemon=True)
        self.error_thread = threading.Thread(target=read_errors, daemon=True)
        self.output_thread.start()
        self.error_thread.start()

    def send(self, raw):
        require(self.child.stdin.write(raw) == len(raw), "Partial command")
        self.child.stdin.flush()

    def receive(self):
        raw = self.messages.get(timeout=25)
        if raw is None:
            self.error_thread.join(timeout=3)
            raise RuntimeError(self.errors.decode("utf-8", "replace"))
        return json.loads(raw)

    def cleanup(self):
        if self.child.poll() is None:
            self.child.stdin.close()
            try:
                self.child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.child.kill()
                self.child.wait(timeout=5)
        for stream in (self.child.stdin, self.child.stdout, self.child.stderr):
            stream.close()


def exercise(state, changed, milestone):
    candidate = Path("O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208/guardian-with-handoff.py")
    guardian = Process(REAL_GUARDIAN, (str(candidate), CANDIDATE_SHA256, str(state),
                                     "original-release-replaced" if changed else "original-release-valid", milestone))
    parent = None
    try:
        ready = guardian.receive()
        require(set(ready)=={"status","reservation"} and ready["status"]=="LEASE_READY", "Legacy ready shape")
        parent = Process(REAL_PARENT)
        identity = parent.receive()
        require(identity["pid"] == parent.child.pid, "Physical child PID")
        guardian.send(json.dumps(dict(command="BIND_ORIGINAL", **identity)).encode() + b"\n")
        bound = guardian.receive()
        require(set(bound)=={"status","pid","callerPid","creationFiletime"}, "Legacy bound shape")
        require(bound["status"] == "ORIGINAL_BOUND" and bound["callerPid"] == os.getpid() and
                bound["pid"] == identity["pid"] and bound["creationFiletime"] == identity["creationFiletime"],
                "Original process identity")
        reservation = ready["reservation"]
        original = state / (reservation + "-original.json")
        acquired = state / (reservation + "-acquired.json")
        active = state / "active.json"
        receipt = state / (reservation + "-released.json")
        saved_original, saved_acquired, saved_active = (p.read_bytes() for p in (original, acquired, active))
        parent.send(b"exit\n")
        require(parent.child.wait(timeout=15) == 0, "Original child zero")
        if changed:
            prior = original.with_suffix(".before")
            original.rename(prior)
            original.write_bytes(saved_original)
            require(original.stat().st_ino != prior.stat().st_ino and original.read_bytes() == prior.read_bytes(),
                    "Replacement fixture")
        guardian.send(b'{"command":"RELEASE"}\n')
        if changed:
            require(guardian.child.wait(timeout=25) != 0, "Replacement released")
            guardian.error_thread.join(timeout=3)
            require(b"R4_RELEASE_RECORD_CHANGED:" in guardian.errors and not receipt.exists()
                    and active.read_bytes() == saved_active, "Replacement did not retain reservation")
        else:
            require(guardian.receive() == {"status":"LEASE_RELEASED"}, "Release acknowledgement")
            require(guardian.child.wait(timeout=25) == 0 and not active.exists(), "Release terminal status")
            released = json.loads(receipt.read_bytes())
            require(released["reservation"] == reservation and released["parentExitCode"] == 0
                    and released["milestone"] == milestone, "Release receipt")
        require(original.read_bytes() == saved_original and acquired.read_bytes() == saved_acquired, "Original bytes")
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    require(os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "Wrong host")
    results=[]
    for milestone in ("BKL-046","BKL-049","BKL-051"):
        for changed in (False,True):
            with tempfile.TemporaryDirectory(prefix="DSG-release-", dir=ROOT) as folder:
                scratch=Path(folder)
                require(scratch.resolve().parent==ROOT.resolve(),"Scratch containment")
                state=scratch/"state"
                state.mkdir()
                exercise(state,changed,milestone)
                results.append(dict(milestone=milestone,replacedRecord=changed,released=not changed))
    print(json.dumps({"schema":"BKL046_R4_R18_LEGACY_PROTOCOL_COMPATIBILITY_V1","results":results,
                      "candidateSha256":CANDIDATE_SHA256, "canonicalRegistryAccesses":0,
                      "nativeAdmissionRequested":False, "pixInsightStarted":False},sort_keys=True,indent=2))



if __name__ == "__main__":
    main()
