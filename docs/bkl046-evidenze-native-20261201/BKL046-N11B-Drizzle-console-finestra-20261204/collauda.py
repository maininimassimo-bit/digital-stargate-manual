from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile
import time
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD_WIN=BASE/"BKL046-Orion-XDRZ-DQ-finestra-R4-20261204"
CORE=BASE/"BKL046-Orion-XDRZ-DQ-R4-replica-20261204"/"collauda.py"
STAGE=BASE/"BKL046-N11B-Drizzle-avvio-custodito-20261204"
PIN_WIN="e29efddeac25ed1b4fcc2e59c0e2fcad50d42fa6987fcdff8e08b8105daf63b4"
PIN_PS="4fc64a0a08731d8e42f343b651e1f87a9e7bf97ca0ad2c2202f7975410848fec"
OP="BKL046_N11B_COMBINED_WITNESS_NATIVE_001"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,f"CONSOLE_FIXTURE_PIN:{path.name}")
    return raw


def wait_text(reader):
    stop=time.monotonic()+5
    while time.monotonic()<stop:
        text=reader()
        if "DSG_N11B_DONE" in text:
            return text
        time.sleep(.025)
    raise ValueError("CONSOLE_FIXTURE_TIMEOUT")


def labels(issue,raw):
    binding=issue["binding"]
    return ("DSG_N11B_WAIT "+binding["reservation"]+" "+binding["entrySha256"]+"\n"
            "DrizzleIntegration rehearsal finished\n"
            "DSG_N11B_DONE "+binding["reservation"]+" "+binding["entrySha256"]+" "+digest(raw))


def prepare_receipt(work, source, libraries, guard, reservation, proof, state, code, node, stage_data):
    adapter,joint,context=libraries
    _,q,_,_=context
    stage=work/"stage"
    stage.mkdir()
    active=(state/"active.json").read_bytes()
    acquired=(state/f"{reservation}-acquired.json").read_bytes()
    original=(state/f"{reservation}-original.json").read_bytes()
    activation=dict(reservation=reservation,activeSha256=digest(active),originalSha256=digest(original))
    frame=dict(operation=OP,reservation=reservation,manifestSha256=context[0]["R4_MANIFEST"],
               pid=proof["pid"],callerPid=proof["callerPid"],creationFiletime=proof["creationFiletime"],
               activeSha256=digest(active),originalSha256=digest(original))
    plan,catalog=stage_data["prepare"](stage,code.parent/"MANIFEST-R4.json",stage/"state",libraries,
                                        test_only=True,activation=activation)
    (stage/"state").mkdir()
    for name,raw in (("active.json",active),(f"{reservation}-acquired.json",acquired),(f"{reservation}-original.json",original)):
        joint["write_once"](stage/"state"/name,raw)
    # Numerical windows are still simulated. The separate WinForms process is bound through its real Windows handle.
    _,kwargs,_=adapter["fixture"](context,"detector")
    synthetic=dict(kwargs["native"],creationFiletime=str(int(proof["creationFiletime"])+1),
                   pid=1 if guard.pid!=1 else 2)
    need(synthetic["pid"] not in (guard.pid,proof["pid"],proof["callerPid"]),"CONSOLE_FIXTURE_IDS")
    ticket=stage_data["ticket"](adapter,context,(active,acquired,original),frame,catalog,digest(catalog),
                                 synthetic,mode="REPLICA")
    joint["write_once"](stage/"ticket.json",q["encode"](ticket))
    old=q["decode"](kwargs["native_receipt"])
    joint["write_once"](stage/"frames.json",q["encode"](old["geometry"]+old["dq"]))
    run=sp.run([node,source/"simula.cjs",stage,"success"],capture_output=True,timeout=18)
    need(run.returncode==0,run.stderr.decode(errors="replace"))
    return stage,ticket


def state_bytes(state,reservation):
    return tuple((state/name).read_bytes() for name in ("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"))


def testcase(mode,data,code,node,scratch,details):
    gui,win,windows,core,stage_data,libraries,helper,observer=data
    Original,Owned,Windows=windows
    with tempfile.TemporaryDirectory(prefix="BKL046-XDRZ-R4-",dir=scratch) as root,ExitStack() as stack:
        work=Path(root)
        state=work/"state-replica"
        guard=stack.enter_context(sp.Popen([sys.executable,"-I","-S","-B","-c",core["ENTRY"],str(code),str(state),OP],
                                  stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(core["cleanup"],guard)
        ready=core["wait_record"](guard)
        need(ready["status"]=="LEASE_READY","CONSOLE_FIXTURE_NOT_READY")
        reservation=ready["reservation"]
        original,paths,hwnd=win["launch_window"](core,stack,work/"original",gui)
        process=Original(SimpleNamespace(child=original))
        owned=Owned(process)
        other,foreign_paths,other_hwnd=win["launch_window"](core,stack,work/"decoy",gui)
        decoy=Owned(Original(SimpleNamespace(child=other)))
        need(owned._same()==hwnd and decoy._same()==other_hwnd and hwnd!=other_hwnd,
             "CONSOLE_FIXTURE_WINDOW_SELECTION")
        core["cmd"](guard,dict(command="BIND_ORIGINAL",**process.identity))
        proof=core["wait_record"](guard)
        need(proof==dict(process.identity,status="ORIGINAL_BOUND",callerPid=os.getpid()),"CONSOLE_FIXTURE_R4_BINDING")
        baseline=state_bytes(state,reservation)
        stage,ticket=prepare_receipt(work,STAGE,libraries,guard,reservation,proof,state,code,node,stage_data)
        kernel=helper["kernel"]()
        helper["hold_directory"](kernel,stack,stage)
        receip=stage/"receipt.json"
        _,raw=helper["inspect_record"](kernel,stack,receip)
        binding=dict(reservation=reservation,entrySha256=ticket["binding"]["entrySha256"],receiptSha256=digest(raw))
        expected=labels(ticket,raw)
        # Both top-level windows have the same title. The decoy also displays the exact valid markers.
        foreign_paths["MarkerPath"].write_text(expected,encoding="ascii")
        supplied=expected if mode=="positive" else expected.replace(binding["receiptSha256"],"b"*64)
        paths["MarkerPath"].write_text(supplied,encoding="ascii")
        api=Windows()
        reader=lambda:win["console"](api,owned)
        def snapshot(window):
            return {**window.identity,"hwnd":window._same()}

        wait_text(reader)
        wait_text(lambda:win["console"](api,decoy))
        if mode=="wrongMarker":
            for label,readable,state_check,error in (
                ("originalWrongReceipt",reader,lambda:snapshot(owned),"N11B_CONSOLE_MARKER_BINDING"),
                ("decoyValidMarkers",lambda:win["console"](api,decoy),
                 lambda:snapshot(decoy),"N11B_CONSOLE_FOREIGN_WINDOW"),
            ):
                try:
                    observer["evidence"](identity=owned.identity,snapshot=state_check,read_text=readable,
                        capture=lambda: (_ for _ in ()).throw(ValueError("UNAUTHORIZED_CAPTURE")),receipt_raw=raw,binding=binding)
                except ValueError as exc:
                    need(str(exc)==error,label)
                else:
                    raise ValueError("CONSOLE_FIXTURE_FALSE_ACCEPTANCE")
            need(original.poll() is None and other.poll() is None,"CONSOLE_FIXTURE_NEGATIVE_SIDE_EFFECT")
            guard.stdin.close()
            need(guard.wait(timeout=10)!=0 and state_bytes(state,reservation)==baseline
                 and not (state/f"{reservation}-released.json").exists(),"CONSOLE_FIXTURE_NOT_RETAINED")
            return dict(case=mode,wrongReceiptRejected=True,matchingDecoyRejected=True,reservationRetained=True,
                        closeActions=0)
        proof_ui,text,bmp=observer["evidence"](identity=owned.identity,snapshot=lambda:snapshot(owned),read_text=reader,
                              capture=owned.capture_bmp,receipt_raw=raw,binding=binding)
        need(proof_ui["authorizesClose"] is False,"CONSOLE_FIXTURE_AUTHORITY")
        details.mkdir()
        win["store"](details,"receipt.json",raw)
        win["store"](details,"console.txt",text.encode())
        win["store"](details,"frame.bmp",bmp)
        win["store"](details,"identity.json",win["json_line"](proof_ui))
        need(observer["before_close"](proof_ui,snapshot=lambda:snapshot(owned),read_text=reader,
                                      receipt_raw=receip.read_bytes()),"CONSOLE_FIXTURE_BEFORE_CLOSE")
        need(state_bytes(state,reservation)==baseline,"CONSOLE_FIXTURE_BEFORE_CLOSE_RECORDS")
        owned.request_close_once()
        need(original.wait(timeout=10)==0 and process._facts()["exited"] is True and process._facts()["exitCode"]==0
             and decoy._same()==other_hwnd and other.poll() is None,"CONSOLE_FIXTURE_ORIGINAL_EXIT")
        core["cmd"](guard,dict(command="RELEASE"))
        need(core["wait_record"](guard)=={"status":"LEASE_RELEASED"} and guard.wait(timeout=10)==0,
             "CONSOLE_FIXTURE_RELEASE")
        released=(state/f"{reservation}-released.json").read_bytes()
        win["store"](details,"released.json",released)
        return dict(case=mode,sameHandleExitZero=True,matchingDecoySurvived=True,reservationReleasedAfterExit=True,
                    framePixels=proof_ui["framePixels"],closeActions=1)


def negative_text(observer):
    reservation="b932abf4-fba0-4d7a-90da-531e1f55ade1"
    entry,receipt="a"*64,"b"*64
    wait=f"DSG_N11B_WAIT {reservation} {entry}"
    done=f"DSG_N11B_DONE {reservation} {entry} {receipt}"
    observer["transcript"](wait+"\r\nunrelated\r\n"+done,reservation,entry,receipt)
    cases={}
    for name,body,error in (
        ("wrongOrder",done+"\n"+wait,"N11B_CONSOLE_MARKER_BINDING"),
        ("duplicate",wait+"\n"+done+"\n"+done,"N11B_CONSOLE_MARKER_BINDING"),
        ("malformed",wait+"\n"+done+" suffix","N11B_CONSOLE_MARKER_SHAPE"),
        ("missingWait",done,"N11B_CONSOLE_MARKER_BINDING"),
    ):
        try:
            observer["transcript"](body,reservation,entry,receipt)
        except ValueError as exc:
            need(str(exc)==error,str(exc))
            cases[name]=str(exc)
        else:
            raise ValueError("CONSOLE_FIXTURE_INVALID_TEXT_ACCEPTED")
    return cases


def main():
    scratch,code,node,runtime,out=map(Path,sys.argv[1:])
    win={}
    core={}
    exec(compile(read(OLD_WIN/"collauda.py",PIN_WIN),str(OLD_WIN/"collauda.py"),"exec"),
         win:=dict(__file__=str(OLD_WIN/"collauda.py"),__name__="n11b_window_fixture"))
    exec(compile(read(CORE,win["CORE"]),str(CORE),"exec"),
         core:=dict(__file__=str(CORE),__name__="n11b_core_fixture"))
    read(code,core["GUARD"])
    read(node,core["NODE"])
    read(Path(sys.executable),core["PYTHON"])
    read(win["POWERSHELL"],win["SHELL_PIN"])
    read(STAGE/"prepara.py","0b7084cd4d55c56a223aee022091836545f0f760f9ef71a1254d370e6311c5a0")
    read(STAGE/"simula.cjs","9ba61c6ccad4934913c48f0a3a769ef28c003e1bada2fd11a49ed502bd62eb7d")
    stage_data=runpy.run_path(str(STAGE/"prepara.py"))
    libraries=stage_data["load"](runtime)
    observer=runpy.run_path(str(HERE/"osserva.py"))
    helper_file=BASE/"BKL046-MARS-v12-custodia-testimone-20261204"/"custodia.py"
    helper={}
    exec(compile(read(helper_file,core["PIN_CUSTODY"]),str(helper_file),"exec"),helper)
    helper["MAX_RECORD_BYTES"]=1_000_000
    windows=win["prepared_windows"]()
    gui=read(OLD_WIN/"finestra.ps1",PIN_PS).decode("ascii")
    before=core["canonical_inputs"](code.parent/"state")
    evidence=out.parent/(out.stem+"-custodia")
    evidence.mkdir()
    data=(gui,win,windows,core,stage_data,libraries,helper,observer)
    runs=[]
    for rep in (1,2):
        section=evidence/str(rep)
        section.mkdir()
        runs.append([testcase(case,data,code,node,scratch,section/case) for case in ("positive","wrongMarker")])
    need(runs[0]==runs[1] and before==core["canonical_inputs"](code.parent/"state"),"CONSOLE_FIXTURE_CANONICAL_STATE")
    archive=out.with_suffix(".zip")
    with ZipFile(archive,"x",compression=ZIP_DEFLATED) as z:
        for path in sorted(evidence.rglob("*")):
            if path.is_file():
                z.writestr(ZipInfo(path.relative_to(evidence).as_posix(),(2026,12,4,0,0,0)),
                           path.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as z:
        need(all(z.read(name)==(evidence/name).read_bytes() for name in z.namelist()),"CONSOLE_FIXTURE_ARCHIVE_REREAD")
    report=dict(schema="BKL046_N11B_ORIGINAL_WINDOW_REHEARSAL_V1",runsIdentical=True,cases=runs[0],
                rejectedTranscripts=negative_text(observer),evidenceZipSha256=digest(archive.read_bytes()),
                actualWinForms=True,drizzleWindowsSimulated=True,nativeExecutions=0,
                canonicalAdmission=False,canonicalRecordsByteIdentical=True)
    win["store"](out.parent,out.name,win["json_line"](report))
    print(json.dumps(runs[0]))


if __name__=="__main__":
    main()