from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile
from uuid import uuid4


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REFERENCE = BASE / "BKL046-Orion-XDRZ-DQ-R4-replica-20261204" / "collauda.py"
JOINT = BASE / "BKL046-N11B-Drizzle-cattura-testimoni-20261204"
CUSTODY = BASE / "BKL046-MARS-v12-custodia-testimone-20261204" / "custodia.py"
REF_PIN = "d0f78857d70990949c424cec0653ff8f50e17735fd9156a473b5a32e42e32d89"
JOINT_PIN = "bfb7e0590ae1afbda14324e4778f593d7763fa4e84c7b47dfc882db43b435b55"
BODY_PIN = "b5dfd0c87b7b728837e95dfb1a8cfc8badd2f8c1f5daf7bfc8b2a7b946798aab"
OP = "BKL046_N11B_COMBINED_WITNESS_R4_REPLICA_001"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw = path.read_bytes()
    need(digest(raw)==pin,f"REPLICA_DEPENDENCY:{path.name}")
    return raw


def active_state(state, guardian, reservation, identity=None):
    raw = (state/"active.json").read_bytes()
    record = json.loads(raw)
    need(record["operation"]==OP and record["coordinatorPid"]==guardian.pid
         and record["reservation"]==reservation,"REPLICA_RESERVATION")
    need(raw==(state/f"{reservation}-acquired.json").read_bytes(),"REPLICA_ACQUIRED")
    if identity is not None:
        original = json.loads((state/f"{reservation}-original.json").read_bytes())
        need(original==dict(pid=identity["pid"],creationFiletime=int(identity["creationFiletime"]),
                            callerPid=os.getpid()),"REPLICA_ORIGINAL")
    return raw


def hold_files(stage,plan,helper,stack):
    kernel = helper["kernel"]()
    for path in (stage,stage/"geometry",stage/"dq"):
        need(path.resolve(strict=True)==path,"REPLICA_NONLOCAL_STAGE")
        helper["hold_directory"](kernel,stack,path)
    pins = {}
    seen = set()
    for path in [Path(file) for file in plan["assets"]] + [stage/"plan.json",stage/"entry.js",stage/"frames.json"]:
        identity,raw = helper["inspect_record"](kernel,stack,path)
        need(identity not in seen,"REPLICA_FILE_ID_COLLISION")
        seen.add(identity)
        pins[path.name if path.parent==stage else path.as_posix()] = digest(raw)
    need(all(pins[path]==expected for path,expected in plan["assets"].items()),"REPLICA_INPUT_CHANGED")
    return pins


def denied(path):
    try:
        # Opening alone requests write permission. Zero bytes are written on either branch.
        with path.open("ab"):
            raise ValueError("RECEIPT_CUSTODY_WRITE_ALLOWED")
    except PermissionError:
        pass


def retained(mode, guardian, state, reservation, active, scope):
    reason = {"earlyRelease":"ORIGINAL_PARENT_NOT_EXITED","wrongRequest":"ORIGINAL_RECEIPT_SCOPE",
              "wrongDigest":"ORIGINAL_RECEIPT_SCOPE", "foreignRunBinding":"N11B_REPLICA_SCOPE"}[mode]
    need(active_state(state,guardian,reservation,scope)==active,"REPLICA_RETAINED_STATE")
    need(not (state/f"{reservation}-released.json").exists(),"REPLICA_UNEXPECTED_RELEASE")
    return dict(case=mode,rejected=reason,reservationRetained=True,releaseReceiptAbsent=True)


def test(mode,scratch,coordinator,node,ref,joint,q,context,np):
    helper = {}
    exec(compile(read(CUSTODY,ref["PIN_CUSTODY"]),str(CUSTODY),"exec"),helper)
    # The pinned helper uses a 16 KiB limit for transition metadata. The combined numeric receipt
    # has its own 1 MB parser limit. Raise the read cap only for this isolated in-memory replica.
    helper["MAX_RECORD_BYTES"] = 1_000_000
    python = [sys.executable,"-I","-S","-B"]
    cmd, wait, cleanup = (ref[key] for key in ("cmd","wait_record","cleanup"))
    with tempfile.TemporaryDirectory(prefix="BKL046-XDRZ-R4-",dir=scratch) as name,ExitStack() as stack:
        work = Path(name)
        stage = work/"stage"
        stage.mkdir()
        state = work/"state-replica"
        guard = stack.enter_context(sp.Popen([*python,"-c",ref["ENTRY"],str(coordinator),str(state),OP],
                                  stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(cleanup,guard)
        ready = wait(guard)
        need(ready["status"]=="LEASE_READY","REPLICA_NOT_ADMITTED")
        reservation = ready["reservation"]
        active = active_state(state,guard,reservation)
        child = stack.enter_context(sp.Popen([str(node),str(HERE/"testimone.cjs"),str(stage),str(JOINT/"simula.cjs")],
                                  stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(cleanup,child)
        need(wait(child)=={"state":"WAIT_BOUND","pid":child.pid},"REPLICA_WITNESS_NOT_READY")
        created = ref["process_creation"](child.pid)
        cmd(guard,dict(command="BIND_ORIGINAL",pid=child.pid,creationFiletime=created))
        need(wait(guard)==dict(status="ORIGINAL_BOUND",pid=child.pid,creationFiletime=created,
                              callerPid=os.getpid()),"REPLICA_BIND_NOT_ACKNOWLEDGED")
        plan,binding = joint["stage"](stage,q,context,np)
        scope = dict(binding,operation=OP,reservation=reservation,request=str(uuid4()),
                     pid=child.pid,creationFiletime=created)
        plan["binding"] = scope
        plan_raw = q["encode"](plan)
        (stage/"plan.json").write_bytes(plan_raw)
        script = read(JOINT/"cattura.js",BODY_PIN)
        need(script.count(b"__BOUND_PLAN__")==1,"REPLICA_RENDER")
        rendered = script.replace(b"__BOUND_PLAN__",plan_raw)
        (stage/"entry.js").write_bytes(rendered)
        frames_pin = digest((stage/"frames.json").read_bytes())
        pins = hold_files(stage,plan,helper,stack)
        need((pins["plan.json"],pins["entry.js"],pins["frames.json"])==
             (digest(plan_raw),digest(rendered),frames_pin),"REPLICA_PLAN_CUSTODY")
        need(active_state(state,guard,reservation,scope)==active,"REPLICA_ACTIVE_BEFORE_RUN")
        command = dict(scope,command="RUN",planFileSha256=digest(plan_raw))
        receipt = stage/"receipt.json"
        if mode=="foreignRunBinding":
            cmd(child,dict(command,planFileSha256="a"*64))
            need(child.wait(timeout=12)!=0 and b"N11B_REPLICA_SCOPE" in child.stderr.read()
                 and not receipt.exists(),"REPLICA_FOREIGN_RUN")
            guard.stdin.close()
            need(guard.wait(timeout=12)!=0,"REPLICA_GUARDIAN_IGNORED_PIPE_LOSS")
            return retained(mode,guard,state,reservation,active,scope)

        cmd(child,command)
        packet = wait(child)
        kernel = helper["kernel"]()
        _,raw = helper["inspect_record"](kernel,stack,receipt)
        sha = digest(raw)
        ref["received_identity"](packet,scope,raw)
        denied(receipt)
        need(child.poll() is None and guard.poll() is None,"REPLICA_CHILD_OR_GUARDIAN_GONE")
        verified = joint["verify_combined"](raw,sha,scope,q,context,np)
        need(verified["supportsDetectorCoordinateModel"] and not verified["authorizesAdmission"],
             "REPLICA_NUMERIC_RESULT")
        if mode in ("wrongRequest","wrongDigest"):
            forged = (dict(packet,request=str(uuid4())) if mode=="wrongRequest"
                      else dict(packet,receiptSha256="a"*64))
            try:
                ref["received_identity"](forged,scope,raw)
            except ValueError as error:
                need(str(error)=="ORIGINAL_RECEIPT_SCOPE",str(error))
            else:
                raise ValueError("REPLICA_SUBSTITUTION_ACCEPTED")
        if mode=="earlyRelease":
            cmd(guard,dict(command="RELEASE"))
            need(guard.wait(timeout=12)!=0 and b"ORIGINAL_PARENT_NOT_EXITED" in guard.stderr.read(),
                 "REPLICA_PREMATURE_RELEASE")
        cmd(child,dict(command="EXIT",receiptSha256=sha))
        child.stdin.close()
        need(child.wait(timeout=12)==0,"REPLICA_ORIGINAL_EXIT")
        if mode=="positive":
            need(active_state(state,guard,reservation,scope)==active,"REPLICA_ACTIVE_BEFORE_RELEASE")
            cmd(guard,dict(command="RELEASE"))
            need(wait(guard)=={"status":"LEASE_RELEASED"} and guard.wait(timeout=8)==0,"REPLICA_RELEASE")
            released = json.loads((state/f"{reservation}-released.json").read_bytes())
            need(released["operation"]==OP and released["reservation"]==reservation and released["parentExitCode"]==0
                 and not (state/"active.json").exists() and digest(receipt.read_bytes())==sha,"REPLICA_RELEASE_RECEIPT")
            return dict(case=mode,numericalResult=verified["addressing"],originalAcknowledged=True,
                        receiptCustodyHeld=True,releaseAfterObservedExit=True)
        if mode!="earlyRelease":
            guard.stdin.close()
            need(guard.wait(timeout=12)!=0 and b"GUARDIAN_INPUT_LOST_OR_OVERSIZE" in guard.stderr.read(),
                 "REPLICA_PIPE_LOSS_NOT_RETAINED")
        return retained(mode,guard,state,reservation,active,scope)


def main():
    scratch,code,node,numpy_path,out = map(Path,sys.argv[1:])
    need(scratch.drive=="O:" and scratch.resolve(strict=True)==scratch,"REPLICA_VOLUME")
    read(REFERENCE,REF_PIN)
    ref = runpy.run_path(str(REFERENCE))
    for file,pin in ((Path(sys.executable),ref["PYTHON"]),(node,ref["NODE"]),(code,ref["GUARD"]),
                     (JOINT/"collauda.py",JOINT_PIN),(JOINT/"cattura.js",BODY_PIN)):
        read(file,pin)
    joint = runpy.run_path(str(JOINT/"collauda.py"))
    read(joint["DQ_TOOL"],joint["DQ_SHA"])
    q = runpy.run_path(str(joint["DQ_TOOL"]))
    sys.path.insert(0,str(numpy_path))
    import numpy as np

    context = q["load"](np)
    state = code.parent/"state"
    before = ref["canonical_inputs"](state)
    cases = [test(mode,scratch,code,node,ref,joint,q,context,np)
             for mode in ("positive","earlyRelease","wrongRequest","wrongDigest","foreignRunBinding")]
    need(before==ref["canonical_inputs"](state),"REPLICA_CANONICAL_STATE_CHANGED")
    summary = dict(schema="BKL046_N11B_COMBINED_WITNESS_R4_REPLICA_V1",coordinatorSha256=ref["GUARD"],operation=OP,
                   cases=cases,canonicalRecordsByteIdentical=True,canonicalAdmission=False,originalProcessWasNode=True,
                   scannerFixtureOnly=True,graphicalObservationPerformed=False,nativeExecutions=0)
    joint["write_once"](out,q["encode"](summary))
    print(json.dumps({"cases":len(cases),"nativeExecutions":0,"canonicalAdmission":False}))


if __name__=="__main__":
    main()