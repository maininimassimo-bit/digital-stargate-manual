"""Check exit and release for a fresh held photometry replica and a failed one."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess as sp
import sys
from threading import Thread
from uuid import uuid4


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def creation_time(process):
    k = ct.WinDLL("kernel32", use_last_error=True)
    k.GetProcessTimes.argtypes = [w.HANDLE] + [ct.POINTER(w.FILETIME)] * 4
    k.GetProcessTimes.restype = w.BOOL
    times = [w.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(int(process._handle), *(ct.byref(value) for value in times)):
        raise ct.WinError(ct.get_last_error())
    return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime


def send(process, body):
    process.stdin.write(json.dumps(body) + "\n")
    process.stdin.flush()


def wait_for_line(process):
    result = Queue()
    Thread(target=lambda: result.put(process.stdout.readline()), daemon=True).start()
    try:
        raw = result.get(timeout=15)
    except Empty as error:
        raise TimeoutError("COORDINATOR_RESPONSE") from error
    if not raw:
        raise RuntimeError("COORDINATOR_EOF: " + process.stderr.read().strip())
    return json.loads(raw)


def run(base, node, inputs, outcome):
    attempt = base / (outcome + "-" + uuid4().hex)
    attempt.mkdir()
    state = attempt / "state"
    args = dict(cwd=base, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE,
                text=True, encoding="utf-8")
    with sp.Popen([sys.executable, "-I", "-S", "-B", str(base/"guardiano.py"), str(state)], **args) as r4:
        child = None
        try:
            ready = wait_for_line(r4)
            require(ready["status"] == "LEASE_READY", "LEASE_NOT_READY")
            rid = ready["reservation"]
            child = sp.Popen([node, str(base/"padre.cjs"), str(attempt), outcome, *inputs], **args)
            started = creation_time(child)
            send(r4, dict(command="BIND_ORIGINAL", pid=child.pid, creationFiletime=str(started)))
            bound = wait_for_line(r4)
            require(bound == dict(status="ORIGINAL_BOUND",pid=child.pid,creationFiletime=str(started),
                                  callerPid=os.getpid()), "ORIGINAL_BINDING")
            session = w.DWORD()
            k = ct.WinDLL("kernel32", use_last_error=True)
            k.ProcessIdToSessionId.argtypes = [w.DWORD,ct.POINTER(w.DWORD)]
            k.ProcessIdToSessionId.restype = w.BOOL
            require(k.ProcessIdToSessionId(child.pid,ct.byref(session)) and session.value > 0,"INTERACTIVE_SESSION")
            send(child, dict(reservation=rid,request=uuid4().hex,creationFiletime=str(started),session=session.value))
            out, err = child.communicate(timeout=85)
            ok = outcome == "success"
            require(child.returncode == (0 if ok else 9), "ORIGINAL_EXIT:" + err)
            send(r4, dict(command="RELEASE"))
            if ok:
                require(wait_for_line(r4) == {"status":"LEASE_RELEASED"}, "LEASE_NOT_RELEASED")
            else:
                r4.wait(timeout=15)
                diagnostic = r4.stderr.read()
                require(r4.returncode != 0 and "PARENT_FAILED_RESERVATION_RETAINED" in diagnostic,
                        "FAILED_PARENT_WAS_RELEASED")
            r4.wait(timeout=15)
            original = json.loads((state/(rid+"-original.json")).read_bytes())
            require(original["pid"] == child.pid and original["creationFiletime"] == started,
                    "ORIGINAL_READBACK")
            acquired = json.loads((state/(rid+"-acquired.json")).read_bytes())
            release = state/(rid+"-released.json")
            active = state/"active.json"
            final = attempt/"output"/"readback.json"
            if ok:
                receipt = json.loads(release.read_bytes())
                require(r4.returncode == 0 and receipt["reservation"] == rid and receipt["parentExitCode"] == 0
                        and not active.exists() and final.is_file(), "RELEASE_READBACK")
                report = json.loads(out.strip().splitlines()[-1])
                require(report["sha256"] == sha256(final.read_bytes()).hexdigest(), "CHILD_PUBLICATION")
                return dict(outcome=outcome, originalPidBound=True, releaseVerified=True,
                            photoSha256=report["sha256"], endpoints=report["endpoints"])
            require(active.read_bytes() == (state/(rid+"-acquired.json")).read_bytes()
                    and acquired["reservation"] == rid and not release.exists() and not final.exists(),
                    "RETAINED_READBACK")
            return dict(outcome=outcome, originalPidBound=True, reservationRetained=True, publicationAbsent=True)
        finally:
            if child is not None and child.poll() is None:
                child.kill()
                child.wait()
            if r4.poll() is None:
                r4.kill()
                r4.wait()


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    records = [run(root, sys.argv[1], sys.argv[2:], outcome) for outcome in ("success","altered")]
    print(json.dumps(dict(records=records, canonicalAdmissionRequested=False, pixInsightStarted=False)))
