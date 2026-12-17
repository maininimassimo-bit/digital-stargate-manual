"""Exercise the storage against live R4 reservations on a disposable registry."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import runpy
import subprocess as sp
import sys
from threading import Thread
from uuid import uuid4

GUARD="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
ENTRY="""
from pathlib import Path
import runpy,sys
c=runpy.run_path(sys.argv[1])
state=Path(sys.argv[2])
assert state.name=="state-replica" and state!=c["STATE"]
sys.exit(c["serve"]("BKL-046","BKL046_VARIABLE15_STORAGE_REPLICA_001",state=state))
"""

def receive(process):
    q=Queue()
    Thread(target=lambda:q.put(process.stdout.readline()),daemon=True).start()
    line=q.get(timeout=20)
    if not line:
        raise RuntimeError(process.stderr.read().decode(errors="replace")[:2000])
    return json.loads(line)

def say(process, message):
    process.stdin.write((message+"\n").encode())
    process.stdin.flush()

def creation(pid):
    k=ct.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
    k.OpenProcess.restype=w.HANDLE
    k.GetProcessTimes.argtypes=[w.HANDLE]+[ct.POINTER(w.FILETIME)]*4
    k.CloseHandle.argtypes=[w.HANDLE]
    handle=k.OpenProcess(0x1000,False,pid)
    assert handle
    try:
        stamps=[w.FILETIME() for _ in range(4)]
        assert k.GetProcessTimes(handle,*(ct.byref(i) for i in stamps))
        return str((stamps[0].dwHighDateTime<<32)|stamps[0].dwLowDateTime)
    finally:
        k.CloseHandle(handle)

def run(test, code, node, kit, adapter, wire, packed, work):
    work.mkdir()
    state=work/"state-replica"
    out=work/"out"
    out.mkdir()
    processes=[]
    def start(args):
        p=sp.Popen([str(value) for value in args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
        processes.append(p)
        return p
    try:
        guard=start((sys.executable,"-I","-S","-B","-c",ENTRY,code,state))
        lease=receive(guard)
        assert lease["status"]=="LEASE_READY"
        original=start((sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read()"))
        binding=dict(command="BIND_ORIGINAL",pid=original.pid,creationFiletime=creation(original.pid))
        say(guard,json.dumps(binding))
        ack=receive(guard)
        assert ack["status"]=="ORIGINAL_BOUND" and ack["pid"]==original.pid
        assert ack["callerPid"]==os.getpid() and ack["creationFiletime"]==binding["creationFiletime"]
        ctx=work/"context.json"
        ctx.write_text(json.dumps(dict(requestId=str(uuid4()),reservation=lease["reservation"],
            pid=original.pid,creationFiletime=ack["creationFiletime"],callerPid=ack["callerPid"],
            guardianPid=guard.pid,guardianCreationFiletime=creation(guard.pid),subjectSha256="a"*64,
            admissionBindingSha256="b"*64,
            inputManifestSha256="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec")),encoding="ascii")
        client=start((node,kit/"client.cjs",adapter,wire,sys.executable,kit/"verifica-stato.py",
                      code,state,ctx,packed,out,test))
        ready=receive(client)
        assert ready["stage"]=="READY" and ready["observed"]>=3
        if test=="lost":
            original.stdin.close()
            assert original.wait(timeout=10)==0
            assert (state/"active.json").exists(), "Reservation should remain held"
        say(client,"seal")
        client.stdin.close()
        finished=receive(client)
        assert client.wait(timeout=10)==0 and finished["stage"]=="DONE"
        if test!="lost":
            original.stdin.close()
            assert original.wait(timeout=10)==0
        say(guard,json.dumps({"command":"RELEASE"}))
        assert receive(guard)["status"]=="LEASE_RELEASED"
        assert guard.wait(timeout=10)==0
        assert not (state/"active.json").exists()
        released=json.loads((state/(lease["reservation"]+"-released.json")).read_bytes())
        assert released["parentExitCode"]==0 and released["reservation"]==lease["reservation"]
        return dict(ready=ready,finished=finished,replicaReleased=True,
                    originalWasLiveDuringSeal=test!="lost",canonicallyAdmitted=False)
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=7)

if __name__=="__main__":
    code,node,kit,adapter,wire,packed,work,report=map(Path,sys.argv[1:])
    assert sha256(code.read_bytes()).hexdigest()==GUARD
    work.mkdir()
    result={name:run(name,code,node,kit,adapter,wire,packed,work/name) for name in ("live","lost")}
    with report.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(dict(results=result,coordinatorSha256=GUARD,
                       nativeExecutions=0,canonicalRegistryAccessed=False),f,sort_keys=True,indent=2)
        f.write("\n")
