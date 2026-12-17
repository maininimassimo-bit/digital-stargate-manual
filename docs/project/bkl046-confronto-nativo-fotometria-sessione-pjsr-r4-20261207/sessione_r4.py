"""The real R4 guardian runs with a fresh, isolated registry for each trial."""
from contextlib import contextmanager, ExitStack
from ctypes import byref
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess as sp
import sys

from r4_replay import creation_time, send, wait_for_line
from fonte_r4 import ProcessWitness, ReadAuthority, identity, kernel, open_record


OP="BKL046_NATIVE_PHOTOMETRY_COMPARISON"


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def process_session(process):
    value=w.DWORD()
    need(kernel.ProcessIdToSessionId(process.pid,byref(value)) and value.value>0,"PROCESS_SESSION")
    return value.value


@contextmanager
def r4(base,state):
    guardian=sp.Popen([sys.executable,"-I","-S","-B",str(base/"guardiano.py"),str(state)],
                      cwd=base,text=True,encoding="utf-8",stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        ready=wait_for_line(guardian)
        need(ready["status"]=="LEASE_READY","R4_LEASE_READY")
        yield guardian,ready["reservation"]
    finally:
        if guardian.poll() is None:
            guardian.kill()
        guardian.wait()


@contextmanager
def bind(guardian,reservation,state,original):
    creation=creation_time(original)
    send(guardian,dict(command="BIND_ORIGINAL",pid=original.pid,creationFiletime=str(creation)))
    bound=wait_for_line(guardian)
    need(bound==dict(status="ORIGINAL_BOUND",pid=original.pid,creationFiletime=str(creation),
                     callerPid=os.getpid()),"R4_ORIGINAL_BIND")
    with ExitStack() as stack:
        processes=[]
        for process in (original,guardian):
            witness=ProcessWitness(process.pid,creation_time(process),process_session(process))
            stack.callback(witness.close)
            processes.append(witness)
        pin={}
        for leaf in ("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"):
            with open_record(state/leaf) as stream:
                raw=stream.read(8193)
                need(0<len(raw)<=8192,"R4_RECORD_BYTES")
                pin[leaf]=sha256(raw).hexdigest()
        authority=ReadAuthority(state,directory_id=identity(state,directory=True),
           reservation=reservation,original=processes[0],guardian=processes[1],
           caller_pid=os.getpid(),record_pins=pin)
        snapshot=authority.read()
        need(snapshot["operation"]==OP and snapshot["reservation"]==reservation,"R4_SCOPE")
        yield authority


def finish(guardian,state,reservation,outcome):
    send(guardian,dict(command="RELEASE"))
    final=state/f"{reservation}-released.json"
    active=state/"active.json"
    if outcome=="success":
        need(wait_for_line(guardian)=={"status":"LEASE_RELEASED"} and guardian.wait(timeout=12)==0,
             "R4_RELEASE_FAILED")
        record=json.loads(final.read_bytes())
        need(record["reservation"]==reservation and record["parentExitCode"]==0 and not active.exists(),
             "R4_RELEASE_READBACK")
        return {"releaseVerified":True}
    guardian.wait(timeout=12)
    need(guardian.returncode!=0 and "PARENT_FAILED_RESERVATION_RETAINED" in guardian.stderr.read()
         and not final.exists() and active.read_bytes()==(state/f"{reservation}-acquired.json").read_bytes(),
         "R4_RESERVATION_NOT_RETAINED")
    return {"reservationRetained":True}
