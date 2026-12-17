"""One audited SCM dispatch for an exact, staged DECam signing request."""
from base64 import b64decode,b64encode
from contextlib import contextmanager, ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import sys
from time import monotonic,sleep


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/deployment-r5")
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
SERVICE="DSGDecamV4Deployment"
ROLE="S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561"
MANIFEST="1e55fb36c207c5ccecd978bda17c7bfba5dcaf6188b6d1c33a911738a779f64c"
COMMISSIONING="e52efb27fc2d0a3eba909376d457b6b87bba71a9eccab4eab74cd3c311a591ed"
TRUST="fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
HASH=re.compile("[a-f0-9]{64}")
ACTIVATE=("BKL046-MARS-DECam-Avvio-SCM-R5-20261210/avvia-scm.py",
          "aa5502d7da67a4061ac2ffc383b99edeb2280a3f9558a53ec47d3000f64c32c5")
INSTALLER=("BKL046-MARS-DECam-Installazione-Avvio-Deployment-R5-Scadenze-20261210/installa-inattivo.py",
           "7aa13a2bc5ce58970168e8003564eb07eb15e559a728591f54e2039be36e3ec7")
DISPATCH=("BKL046-MARS-DECam-Dispatch-Deployment-R5-20261210/dispatcher.py",
          "f20fcc816ea47ea673d51ba52e6c8789fd7479873877d27b3c67438ab4c009fc")


def need(test,label):
    if not test:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    need(path.resolve(strict=True)==path,"DECAM_DEPLOYMENT_START_DEPENDENCY_PATH")
    raw=path.read_bytes()
    need(digest(raw)==pin,"DECAM_DEPLOYMENT_START_DEPENDENCY_PIN")
    return raw


def load(spec,root=BASE):
    leaf,pin=spec
    path=root/leaf
    raw=read(path,pin)
    module={"__name__":"pinned_deployment_activation","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def verify_runtime(root):
    manifest_raw=read(root/"manifest.json",MANIFEST)
    for item in json.loads(manifest_raw)["files"]:
        content=read(root/item["path"],item["sha256"])
        need(len(content)==item["length"],"DECAM_DEPLOYMENT_START_LENGTH")
    return load(DISPATCH,root)


def state_identity(row):
    return {key:row[key] for key in ("name","account","configuredType","runtimeType","startMode","sidType")}


def stopped(row):
    return row["state"]==1 and row["pid"]==0 and row["winError"]==row["serviceError"]==0


def commissioning(row):
    need(stopped(row) and row["name"]==SERVICE and row["account"].casefold()==("NT SERVICE\\"+SERVICE).casefold() and
         row["imagePathSha256"]==COMMISSIONING and row["configuredType"]==row["runtimeType"]==16 and
         row["startMode"]==3 and row["sidType"]==3,"DECAM_DEPLOYMENT_START_BASELINE")


def run_once(folder, context, *, observe, read_image, set_image, start, verify, response, save,
             clock=monotonic, delay=sleep):
    before=observe()
    commissioning(before)
    previous=read_image()
    issued=context["command"]
    image_pin=digest(issued.encode("utf-8"))
    need(digest(previous.encode("utf-8"))==COMMISSIONING and not os.path.lexists(folder),
         "DECAM_DEPLOYMENT_START_ONCE")
    fixed=state_identity(before)
    verify()
    folder.mkdir()
    save(folder,"01-intent",{**context,"imagePathSha256":image_pin,"commissioningImagePathSha256":COMMISSIONING})
    entered=False
    try:
        verify()
        need(observe()==before and read_image()==previous,"DECAM_DEPLOYMENT_START_CONFIG_DRIFT")
        set_image(issued)
        stage={**before,"imagePathSha256":image_pin}
        need(observe()==stage and read_image()==issued,"DECAM_DEPLOYMENT_START_CONFIG_READBACK")
        verify()
        save(folder,"02-prepare-start",{"requestSha256":context["requestSha256"],"imagePathSha256":image_pin})
        entered=True
        start()
        deadline=clock()+42
        pid=None
        while True:
            verify()
            row=observe()
            need(state_identity(row)==fixed and row["imagePathSha256"]==image_pin and
                 read_image()==issued and row["serviceError"]==row["winError"]==0,
                 "DECAM_DEPLOYMENT_START_SERVICE_DRIFT")
            if row["state"]==1:
                need(stopped(row),"DECAM_DEPLOYMENT_START_STOP_UNCERTAIN")
                break
            if row["state"]==4:
                need(row["pid"]>0 and (pid is None or pid==row["pid"]),"DECAM_DEPLOYMENT_START_PID_DRIFT")
                pid=row["pid"]
            need(row["state"] in (2,3,4) and clock()<deadline,"DECAM_DEPLOYMENT_START_TIMEOUT")
            delay(.05)
        raw=response()
        verify()
        need(observe()==row and read_image()==issued,"DECAM_DEPLOYMENT_START_STOP_UNCERTAIN")
        save(folder,"03-response",{"responseSha256":digest(raw),"runningPidObserved":pid})
        set_image(previous)
        need(observe()==before and read_image()==previous,"DECAM_DEPLOYMENT_START_RESTORE")
        receipt={"service":SERVICE,"requestSha256":context["requestSha256"],"policySha256":context["policySha256"],
                 "imagePathSha256":image_pin,"exitCode":0,"serviceStopped":True,
                 "responseSha256":digest(raw),"commissioningImageRestored":True}
        save(folder,"04-stopped",receipt)
        return receipt,raw
    except Exception as error:
        restored=False
        if not entered:
            try:
                if observe()=={**before,"imagePathSha256":image_pin} and read_image()==issued:
                    set_image(previous)
                    restored=observe()==before and read_image()==previous
            except OSError:
                pass
        save(folder,"90-retained",{"startCallEntered":entered,"commissioningRestored":restored,
                                   "failure":type(error).__name__,"inspectBeforeRetry":True})
        raise


@contextmanager
def lock(path,api):
    create=api["api"](api["kernel"],"CreateFileW",
        [w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE],w.HANDLE)
    handle=create(str(path),0x80000000,0,None,4,0x02200000,None)
    if handle==ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        info=path.lstat()
        need(not info.st_file_attributes&0x400 and info.st_nlink==1 and path.resolve(strict=True)==path,
             "DECAM_DEPLOYMENT_START_LOCK_PATH")
        yield
    finally:
        api["close_handle"](handle)


def stage_request(inbox,raw,pin,stable):
    path=inbox/(pin+".json")
    pending=path.with_suffix(".pending")
    need(not os.path.lexists(path) and not os.path.lexists(pending),"DECAM_DEPLOYMENT_START_REQUEST_EXISTS")
    with pending.open("xb") as target:
        target.write(raw)
        target.flush()
        os.fsync(target.fileno())
    snapshot=stable(pending,131072)
    need(snapshot[0]==raw,"DECAM_DEPLOYMENT_START_REQUEST_WRITE")
    pending.rename(path)
    need(stable(path,131072)==snapshot,"DECAM_DEPLOYMENT_START_REQUEST_WRITE")
    return path,snapshot


def snapshot(scm,handle):
    row=scm["snapshot"](handle)
    status=scm["Status"]()
    needed=w.DWORD()
    if not scm["status"](handle,0,ct.byref(status),ct.sizeof(status),ct.byref(needed)):
        raise ct.WinError(ct.get_last_error())
    need((row["state"],row["pid"],row["serviceError"])==(status.state,status.pid,status.serviceError),
         "DECAM_DEPLOYMENT_START_STATUS_MOVED")
    return {**row,"winError":status.winError}


def run_protected(raw,policy_pin):
    need(socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin()
         and Path(sys.executable)==PYTHON,"DECAM_DEPLOYMENT_START_ADMIN_CONTEXT")
    read(PYTHON,PYTHON_PIN)
    approved=load(INSTALLER)
    ship,api,scm=(approved["load"](approved[name]) for name in ("SHIP","ACCESS","SCM"))
    scm["NAME"]=SERVICE
    actuate=load(ACTIVATE)
    installed=INSTALL/"runtime"
    request_pin=digest(raw)
    policy=INSTALL/"policy.json"
    with ExitStack() as stack:
        fences=[]
        for directory,zone in ((INSTALL,"install"),(INSTALL/"inbox","inbox"),(INSTALL/"outbox","outbox")):
            handle,check=stack.enter_context(ship["retained"](directory))
            approved["verify_acl"](handle,approved["sddl"]("S-1-5-32-544",ROLE,zone),api)
            fences.append(check)
        stack.enter_context(lock(INSTALL/"activation.lock",api))
        dispatcher=verify_runtime(installed)
        attest=load(("BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/attestazione-servizio.py",
                     "9a6e3811d4e1598d554938d891a858f911fb62362b39c18ca8799513f2590e58"),
                    installed)["live"]()
        need(attest["status"]=="ATTESTED" and attest["trustSha256"]==TRUST,
             "DECAM_DEPLOYMENT_START_ATTESTATION")
        stable=dispatcher["component"](dispatcher["CONTROL"])["stable"]
        verify_lease=dispatcher["load"](
            installed/"BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py",
            "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e")["canonical_lease"]
        cap=dispatcher["decode"](raw)
        need(type(cap) is dict and cap.get("schema")=="BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1" and
             cap.get("chain",{}).get("trustSha256")==TRUST,"DECAM_DEPLOYMENT_START_REQUEST")
        handoff=b64decode(cap["handoff"],validate=True)
        need(0<len(handoff)<=32768 and digest(handoff)==cap["handoffSha256"],"DECAM_DEPLOYMENT_START_HANDOFF")
        live=dispatcher["decode"](handoff)
        policy_before=stable(policy,4096)
        need(digest(policy_before[0])==policy_pin,"DECAM_DEPLOYMENT_START_POLICY")
        lease=stack.enter_context(verify_lease(scope=live["scope"],fd3=live["fd3"],caller_pid=live["callerPid"],
                                              caller_filetime=live["callerFiletime"]))
        before=lease()
        service,image,change,begin=stack.enter_context(actuate["control_handle"](scm))
        observe=lambda:snapshot(scm,service)
        commissioning(observe())
        final=INSTALL/"outbox"/(request_pin+".json")
        need(not os.path.lexists(final),"DECAM_DEPLOYMENT_START_RESPONSE_EXISTS")
        path,request_before=stage_request(INSTALL/"inbox",raw,request_pin,stable)

        def verify():
            for check in fences:
                check()
            need(lease()==before and stable(path,131072)==request_before and stable(policy,4096)==policy_before,
                 "DECAM_DEPLOYMENT_START_LIVE_DRIFT")

        def response():
            answer=stable(final,132096)[0]
            dispatcher["confirm_response"](answer,cap["handoffSha256"])
            return answer

        ctx={"command":dispatcher["image_path"](request_pin,policy_pin),"requestSha256":request_pin,
             "policySha256":policy_pin,"handoffSha256":cap["handoffSha256"]}
        return run_once(INSTALL/("activation-"+request_pin),ctx,observe=observe,read_image=image,set_image=change,
                        start=begin,verify=verify,response=response,save=actuate["durable"])
if __name__=="__main__":
    try:
        need(len(sys.argv)==2 and HASH.fullmatch(sys.argv[1]),"DECAM_DEPLOYMENT_START_ARGUMENTS")
        request=sys.stdin.buffer.read(126977)
        need(0<len(request)<126977,"DECAM_DEPLOYMENT_START_LENGTH")
        receipt,raw=run_protected(request,sys.argv[1])
        print(json.dumps({**receipt,"response":b64encode(raw).decode("ascii")},sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_DEPLOYMENT_START_FAILED",file=sys.stderr)
        raise SystemExit(13)
