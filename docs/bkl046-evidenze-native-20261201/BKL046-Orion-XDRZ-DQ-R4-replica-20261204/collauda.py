from contextlib import ExitStack
import ctypes
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import subprocess as sp
import sys
import tempfile
from threading import Thread
from uuid import uuid4

GUARD="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
NODE="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
PYTHON="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PIN_CUSTODY="f9d17462e6ed31c52886a9dac7415b2f4a1fd1eac551a3f80b966cbdd6d85664"
PREP="1ffa956feb024eaaa767a0e698d0f3e10a508c69137c73733f86812e3732ed38"
ORACLE="1cbf255a169f3c6f3d3dba41a5dcada7f3207a8d11b57296b96187f6165225e7"
OP="BKL046_ORION_XDRZ_DQ_R4_REPLICA_001"
ROOT=Path(__file__).parent
ENTRY=r"""
from hashlib import sha256
from pathlib import Path
import sys
source,state=map(Path,sys.argv[1:3])
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
assert state.drive=="O:" and state.name=="state-replica" and state.parent.name.startswith("BKL046-XDRZ-R4-")
assert not state.exists() and state.parent.resolve(strict=True)==state.parent
scope={"__name__":"r4_replica_only","__file__":str(source)}
exec(compile(raw,str(source),"exec"),scope)
assert state!=scope["STATE"]
sys.exit(scope["serve"]("BKL-046",sys.argv[3],state=state,scanner=lambda: []))
"""


def need(ok,error):
    if not ok:
        raise ValueError(error)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,"PIN:"+path.name)
    return raw


def cmd(p,value):
    p.stdin.write((json.dumps(value,separators=(",",":"))+"\n").encode())
    p.stdin.flush()


def wait_record(p):
    q=Queue()
    Thread(target=lambda:q.put(p.stdout.readline(8193)),daemon=True).start()
    raw=q.get(timeout=15)
    need(bool(raw) and len(raw)<=8192 and raw.endswith(b"\n"),"MISSING_PIPE_RECORD")
    return json.loads(raw)


def cleanup(p):
    if p.poll() is not None:
        return
    if not p.stdin.closed:
        p.stdin.close()
    try:
        p.wait(timeout=8)
    except sp.TimeoutExpired:
        # These are subprocesses created by this replica, never the canonical guardian.
        p.terminate()
        p.wait(timeout=5)


def process_creation(pid):
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
    k.OpenProcess.restype=w.HANDLE
    k.GetProcessTimes.argtypes=[w.HANDLE,*([ctypes.POINTER(w.FILETIME)]*4)]
    k.CloseHandle.argtypes=[w.HANDLE]
    hand=k.OpenProcess(0x101000,False,pid)
    if not hand:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times=[w.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(hand,*(ctypes.byref(v) for v in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return str((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime)
    finally:
        k.CloseHandle(hand)


def external(argv):
    a=sp.run([str(x) for x in argv],capture_output=True,timeout=25)
    need(a.returncode==0,a.stderr.decode(errors="replace")[-2000:] or "SUBPROCESS_FAILED")
    return json.loads(a.stdout)


def live_record(state,guardian,request,identity=None):
    raw=(state/"active.json").read_bytes()
    row=json.loads(raw)
    need(row["operation"]==OP and row["coordinatorPid"]==guardian.pid and row["reservation"]==request,
         "R4 ACTIVE IDENTITY")
    need((state/f"{request}-acquired.json").read_bytes()==raw,"R4 ACQUIRED BYTES")
    if identity is not None:
        match=json.loads((state/f"{request}-original.json").read_bytes())
        need(match==dict(pid=identity["pid"],creationFiletime=int(identity["creationFiletime"]),
                         callerPid=os.getpid()),"R4 ORIGINAL IDENTITY")
    return raw


def received_identity(packet,scope,raw):
    expected={"state":"RECEIPT_HELD",**scope,"receiptSha256":digest(raw)}
    need(packet==expected,"ORIGINAL_RECEIPT_SCOPE")


def held_files(helper,stack,stage,product,names):
    kernel=helper["kernel"]()
    for path in (stage,product):
        need(path.resolve(strict=True)==path,"CUSTODY_ALIAS")
        helper["hold_directory"](kernel,stack,path)
    seen=set()
    contents={}
    for folder,name in names:
        identity,raw=helper["inspect_record"](kernel,stack,folder/name)
        need(identity not in seen,"CUSTODY_DUPLICATE_ID")
        seen.add(identity)
        contents[name]=raw
    return contents


def test(mode,scratch,coordinator,node,bridge,fixtures,helper):
    python=[sys.executable,"-I","-S","-B"]
    archive=fixtures/"xdrz-maschera.zip"
    with tempfile.TemporaryDirectory(prefix="BKL046-XDRZ-R4-",dir=scratch) as name,ExitStack() as stack:
        work=Path(name)
        stage=work/"stage"
        state=work/"state-replica"
        product=work/"product"
        product.mkdir()
        plan=external([*python,bridge/"prepara.py","stage",archive,stage])
        guard=stack.enter_context(sp.Popen([*python,"-c",ENTRY,str(coordinator),str(state),OP],
                               stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(cleanup,guard)
        ready=wait_record(guard)
        need(ready["status"]=="LEASE_READY","R4_LEASE_READY")
        reservation=ready["reservation"]
        active=live_record(state,guard,reservation)
        child=stack.enter_context(sp.Popen([str(node),str(ROOT/"testimone.cjs"),str(bridge/"simula.cjs"),
                                           str(stage),str(fixtures/"riscontro.json"),str(product)],
                               stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(cleanup,child)
        need(wait_record(child)=={"state":"WAIT_BOUND","pid":child.pid},"REPLICA_CHILD_READY")
        creation=process_creation(child.pid)
        scope=dict(operation=OP,pid=child.pid,creationFiletime=creation,planSha256=plan["planSha256"],
                   request=str(uuid4()),reservation=reservation)
        cmd(guard,dict(command="BIND_ORIGINAL",pid=child.pid,creationFiletime=creation))
        ack=wait_record(guard)
        need(ack==dict(status="ORIGINAL_BOUND",pid=child.pid,creationFiletime=creation,callerPid=os.getpid()),
             "R4 ORIGINAL ACK")
        need(live_record(state,guard,reservation,scope)==active,"RESERVATION_CHANGED_BEFORE_RUN")
        cmd(child,dict(scope,command="RUN"))
        packet=wait_record(child)
        receipt_path=product/"detector.json"
        files=[(stage,n) for n in ("plan.json","entry.js",*plan["files"])]
        files.append((product,"detector.json"))
        contents=held_files(helper,stack,stage,product,files)
        raw=contents["detector.json"]
        received_identity(packet,scope,raw)
        needs_guard_close=False
        if mode in ("wrong_request","wrong_receipt_digest"):
            forged=(dict(packet,request=str(uuid4())) if mode=="wrong_request"
                    else dict(packet,receiptSha256="a"*64))
            try:
                received_identity(forged,scope,raw)
            except ValueError as exc:
                need(str(exc)=="ORIGINAL_RECEIPT_SCOPE","WRONG_REJECTION")
            else:
                raise ValueError("FOREIGN_REQUEST_ACCEPTED")
            needs_guard_close=True
            reason="ORIGINAL_RECEIPT_SCOPE"
        else:
            verified=external([*python,bridge/"prepara.py","validate",archive,stage,fixtures/"valuta.py",
                               receipt_path,plan["planSha256"]])
            need(verified["result"]=="detector" and verified["productionAuthorized"] is False,"NUMERICAL_ONLY")
            need(child.poll() is None and guard.poll() is None,"PROCESS_LOST_DURING_CUSTODY")
            if mode=="early_release":
                cmd(guard,dict(command="RELEASE"))
                need(guard.wait(timeout=12)!=0 and b"ORIGINAL_PARENT_NOT_EXITED" in guard.stderr.read(),
                     "EARLY_RELEASE_NOT_REJECTED")
                reason="ORIGINAL_PARENT_NOT_EXITED"
        cmd(child,dict(command="EXIT",receiptSha256=digest(raw)))
        child.stdin.close()
        need(child.wait(timeout=12)==0,"REPLICA_ORIGINAL_EXIT")
        if mode=="positive":
            try:
                with receipt_path.open("ab"):
                    raise ValueError("CUSTODY_WRITE_SUCCEEDED")
            except PermissionError:
                pass
            need(live_record(state,guard,reservation,scope)==active,"RESERVATION_CHANGED_BEFORE_RELEASE")
            cmd(guard,dict(command="RELEASE"))
            need(wait_record(guard)=={"status":"LEASE_RELEASED"} and guard.wait(timeout=10)==0,"R4 RELEASE")
            need(receipt_path.read_bytes()==raw,"RECEIPT_CHANGED_AFTER_RELEASE")
            released=json.loads((state/f"{reservation}-released.json").read_bytes())
            need(released["reservation"]==reservation and released["operation"]==OP and
                 released["parentExitCode"]==0 and not (state/"active.json").exists(),"LEASE_RELEASED_BYTES")
            return dict(case=mode,receiptCustodyHeld=True,originalAcknowledged=True,
                        releaseAfterObservedExit=True,numericalResult=verified["result"])
        if needs_guard_close:
            guard.stdin.close()
            need(guard.wait(timeout=12)!=0 and b"GUARDIAN_INPUT_LOST_OR_OVERSIZE" in guard.stderr.read(),
                 "GUARDIAN_DID_NOT_RETAIN")
        need(live_record(state,guard,reservation,scope)==active and
             not (state/f"{reservation}-released.json").exists(),"NEGATIVE_RESERVATION_CHANGED")
        return dict(case=mode,rejected=reason,reservationRetained=True,releaseReceiptAbsent=True)


def canonical_inputs(state):
    active=(state/"active.json").read_bytes()
    reservation=json.loads(active)["reservation"]
    return {f:digest((state/f).read_bytes()) for f in ("active.json",f"{reservation}-acquired.json",
                                                     f"{reservation}-original.json")}


def main():
    scratch,code,node,archive,out=map(Path,sys.argv[1:])
    need(scratch.drive=="O:" and scratch.resolve(strict=True)==scratch,"REPLICA_VOLUME")
    read(Path(sys.executable),PYTHON)
    read(node,NODE)
    read(code,GUARD)
    bridge=archive/"BKL046-Orion-XDRZ-DQ-PJSR-20261204"
    fixtures=archive/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
    read(bridge/"prepara.py",PREP)
    read(fixtures/"riscontro.json",ORACLE)
    helper_path=archive/"BKL046-MARS-v12-custodia-testimone-20261204"/"custodia.py"
    helper={}
    exec(compile(read(helper_path,PIN_CUSTODY),str(helper_path),"exec"),helper)
    state=code.parent/"state"
    before=canonical_inputs(state)
    cases=[test(mode,scratch,code,node,bridge,fixtures,helper) for mode in ("positive","early_release","wrong_request","wrong_receipt_digest")]
    need(before==canonical_inputs(state),"CANONICAL_REGISTRY_CHANGED")
    result=dict(schema="BKL046_XDRZ_DQ_R4_REPLICA_BINDING_V1",coordinatorSha256=GUARD,
                operation=OP,cases=cases,canonicalRecordsByteIdentical=True,canonicalAdmission=False,
                scanner="empty fixture result; canonical process inventory not used for replica admission",
                processWasNodeSimulation=True,graphicalObservationPerformed=False,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

