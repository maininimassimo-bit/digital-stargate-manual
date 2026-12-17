"""Start one authorized receipt worker and restore its commissioning command."""
from contextlib import ExitStack, contextmanager
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import socket
import sys
from time import monotonic,sleep,time_ns


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/receipt-r5")
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
MANIFEST="f38a68e8d63c6757fe14d583376f6f5fc8050c0e40388a31a2213ec5fd522312"
HELPER=("BKL046-MARS-DECam-Guardia-Annullamento-SCM-R5-20261210/avvia-deployment.py",
        "9cb3835473f405e83d7d876a3a9ee1354b2ab7e7af1b749725c7c245fddfdb74")
LAYOUT=("admin/layout.py",
        "655b0ea8735d2bb229275123b7f9048c8d143192921535a974bdd441df2c46b2")
HASH=re.compile("[a-f0-9]{64}")
OWNER="S-1-5-32-544"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    need(path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1,
         "DECAM_RECEIPT_ACTIVATION_PATH")
    raw=path.read_bytes()
    need(digest(raw)==pin,"DECAM_RECEIPT_ACTIVATION_PIN")
    return raw


def load(spec):
    leaf,pin=spec
    path=BASE/leaf
    module={"__name__":"pinned_receipt_activation","__file__":str(path)}
    exec(compile(read(path,pin),str(path),"exec"),module)
    return module


def exact(row,names):
    return type(row) is dict and set(row)==set(names)


def ready(row,service,commissioning):
    return (row["name"]==service and row["account"].casefold()==("NT SERVICE\\"+service).casefold() and
            row["imagePathSha256"]==commissioning and row["configuredType"]==row["runtimeType"]==16 and
            row["startMode"]==row["sidType"]==3 and row["state"]==1 and
            row["pid"]==row["winError"]==row["serviceError"]==0)


def request_and_approval(request,approval,*,role,pin,decode,now):
    command,scope=decode(request),decode(approval)
    operations={"arb":{"review"},"rq":{"review"},"deployment":{"enrollment","bindings"},"operator":{"grant"}}
    need(exact(command,("schema","role","operation","trustRaw","compositionRaw","releaseRaw","inputs")) and
         command["schema"]=="BKL046_DECAM_RECEIPT_REQUEST_R5_V1" and command["role"]==role and
         command["operation"] in operations[role] and digest(request)==pin,"DECAM_RECEIPT_ACTIVATION_REQUEST")
    need(exact(scope,("schema","role","operation","requestSha256","subjects","evidenceSha256","notBeforeMs","expiresAtMs"))
         and scope["schema"]=="BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1" and scope["role"]==role and
         scope["operation"]==command["operation"] and scope["requestSha256"]==pin and
         exact(scope["subjects"],("science","composition","release")) and
         all(type(value) is str and HASH.fullmatch(value) for value in (*scope["subjects"].values(),scope["evidenceSha256"])) and
         all(type(value) is int for value in (scope["notBeforeMs"],scope["expiresAtMs"])) and
         scope["notBeforeMs"]<=now<scope["expiresAtMs"] and scope["expiresAtMs"]-scope["notBeforeMs"]<=86400000,
         "DECAM_RECEIPT_ACTIVATION_AUTHORIZATION")
    return command["operation"],scope["expiresAtMs"]


@contextmanager
def console_cancellation():
    received = None

    def receive(number, _frame):
        nonlocal received
        if received is None:
            received = number

    def check():
        need(received is None, "DECAM_RECEIPT_ACTIVATION_CANCELLED")

    previous = {}
    try:
        for kind in (signal.SIGINT, signal.SIGBREAK):
            previous[kind] = signal.signal(kind, receive)
        yield check
    finally:
        for kind, handler in previous.items():
            signal.signal(kind, handler)


def activate(journal,*,service,commissioning,command,scope,observe,image,change,start,verify,response,save,cancel,
             clock=monotonic,wait=sleep):
    def guard():
        cancel()
        verify()
        cancel()

    before=observe()
    need(ready(before,service,commissioning),"DECAM_RECEIPT_ACTIVATION_BASELINE")
    previous=image()
    need(digest(previous.encode())==commissioning and not os.path.lexists(journal),
         "DECAM_RECEIPT_ACTIVATION_ALREADY_USED")
    guard()
    journal.mkdir()
    image_pin=digest(command.encode())
    save(journal,"01-intent",{**scope,"imagePathSha256":image_pin,"commissioningImagePathSha256":commissioning})
    stage={**before,"imagePathSha256":image_pin}
    entered=False
    try:
        guard()
        need(observe()==before and image()==previous,"DECAM_RECEIPT_ACTIVATION_CONFIG_DRIFT")
        cancel()
        change(command)
        need(observe()==stage and image()==command,"DECAM_RECEIPT_ACTIVATION_CONFIG_DRIFT")
        save(journal,"02-before-start",scope)
        guard()
        entered=True
        start()
        deadline=clock()+80
        pid=None
        while True:
            guard()
            row=observe()
            keys=("name","account","configuredType","runtimeType","startMode","sidType","imagePathSha256")
            need(all(row[key]==stage[key] for key in keys) and image()==command and
                 row["winError"]==row["serviceError"]==0,"DECAM_RECEIPT_ACTIVATION_SERVICE_DRIFT")
            if row["state"]==1:
                need(row["pid"]==0,"DECAM_RECEIPT_ACTIVATION_STOP_UNCERTAIN")
                break
            if row["state"]==4:
                need(row["pid"]>0 and (pid is None or pid==row["pid"]),"DECAM_RECEIPT_ACTIVATION_PID_DRIFT")
                pid=row["pid"]
            need(row["state"] in (2,3,4) and clock()<deadline,"DECAM_RECEIPT_ACTIVATION_TIMEOUT")
            wait(.05)
        answer=response()
        guard()
        need(observe()==row and image()==command,"DECAM_RECEIPT_ACTIVATION_STOP_UNCERTAIN")
        saved={**scope,"responseSha256":digest(answer),"runningPidObserved":pid}
        save(journal,"03-response",saved)
        change(previous)
        need(observe()==before and image()==previous,"DECAM_RECEIPT_ACTIVATION_RESTORE")
        cancel()
        receipt={**saved,"service":service,"serviceStopped":True,"commissioningRestored":True}
        save(journal,"04-stopped",receipt)
        return receipt
    except (Exception, KeyboardInterrupt) as error:
        restored=False
        rollback_failure=None
        if not entered:
            try:
                observed,current=observe(),image()
                if observed==stage and current==command:
                    change(previous)
                restored=observe()==before and image()==previous
            except (OSError,ValueError,KeyboardInterrupt) as rollback:
                rollback_failure=type(rollback).__name__
        save(journal,"90-retained",{**scope,"startCallEntered":entered,"commissioningRestored":restored,
                                   "inspectBeforeRetry":True,"failure":type(error).__name__,
                                   "cancelled":isinstance(error,KeyboardInterrupt) or
                                               str(error)=="DECAM_RECEIPT_ACTIVATION_CANCELLED",
                                   "rollbackFailure":rollback_failure})
        raise


def runtime(root):
    need(BASE==root,"DECAM_RECEIPT_ACTIVATION_DEPENDENCY_ROOT")
    pinned=load(LAYOUT)
    ops=load(HELPER)
    helper=pinned["helpers"]()
    ship,access,scm=(helper["load"](helper[key]) for key in ("SHIP","ACCESS","SCM"))
    actuator=ops["load"](ops["ACTIVATE"])
    manifest=read(root/"manifest.json",MANIFEST)
    entries={row["path"]:row["sha256"] for row in json.loads(manifest)["files"]}
    for leaf,expected in entries.items():
        read(root/leaf,expected)
    service_path=root/pinned["ENTRY"]
    service=ops["load"]((pinned["ENTRY"],entries[pinned["ENTRY"]]),root)
    need(Path(service["__file__"])==service_path,"DECAM_RECEIPT_ACTIVATION_ENTRY")
    return pinned,ops,helper,ship,access,scm,actuator,service


def review_records(root,approval_path,approval_raw,observed,stable,decode):
    policy=observed.get("reviewPolicySha256")
    need(type(policy) is str and HASH.fullmatch(policy),"DECAM_REVIEW_GATE_POLICY_UNATTESTED")
    evidence=decode(approval_raw)["evidenceSha256"]
    bindings=((root/"review-policy.json",4096,policy),
              (approval_path.with_suffix(".verdict.json"),4096,evidence),
              (approval_path.with_suffix(".report.txt"),8192,None))
    records=[]
    for path,limit,pin in bindings:
        record=stable(path,limit)
        need(pin is None or digest(record[0])==pin,"DECAM_RECEIPT_ACTIVATION_EVIDENCE_PIN")
        records.append((path,limit,record))
    return records


def main(role,pin,cancel):
    need(socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin()
         and Path(sys.executable)==PYTHON and ROOT==INSTALL/"admin" and HASH.fullmatch(pin),
         "DECAM_RECEIPT_ACTIVATION_ADMIN_CONTEXT")
    read(PYTHON,PYTHON_PIN)
    pinned,ops,helper,ship,access,scm,actuator,service=runtime(INSTALL)
    role_guard=service["load"](service["ROLE"])
    command=role_guard["image_path"](role,pin)
    name,_,commissioning=role_guard["ROLES"][role]
    scm["NAME"]=name
    stable=service["load"](service["STABLE"])["stable"]
    role_root=INSTALL/"roles"/role
    request,approval,final=(role_root/part/(pin+".json") for part in ("inbox","approved","outbox"))
    layout=pinned["compartments"](OWNER)
    with ExitStack() as stack:
        fences=[]
        for part in ("","roles","roles/"+role,*("roles/"+role+"/"+leaf for leaf in ("inbox","approved","outbox","consumed"))):
            handle,check=stack.enter_context(ship["retained"](INSTALL/part))
            helper["verify_acl"](handle,layout[part],access)
            fences.append(check)
        handle,check=stack.enter_context(ship["retained"](ROOT))
        helper["verify_acl"](handle,f"O:{OWNER}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{OWNER})",access)
        fences.append(check)
        stack.enter_context(ops["lock"](INSTALL/"activation.lock",access))
        request_record,approval_record=stable(request,262144),stable(approval,8192)
        operation,expires=request_and_approval(request_record[0],approval_record[0],role=role,pin=pin,
                                                decode=service["decode"],now=time_ns()//1_000_000)
        observed=service["load"](service["TRUST"])["live"]()
        need(observed["status"]=="ATTESTED","DECAM_RECEIPT_ACTIVATION_ATTESTATION")
        records=review_records(INSTALL,approval,approval_record[0],observed,stable,service["decode"]) if role in ("arb","rq") else ()
        approval_pin=digest(approval_record[0])

        def verify():
            for check in fences:
                check()
            need(time_ns()//1_000_000<expires and stable(request,262144)==request_record and
                 stable(approval,8192)==approval_record and all(stable(path,limit)==record
                     for path,limit,record in records),"DECAM_RECEIPT_ACTIVATION_INPUT_DRIFT")

        def response():
            raw=stable(final,262144)[0]
            row=service["decode"](raw)
            need(exact(row,("schema","role","operation","requestSha256","approvalSha256","result")) and
                 row["schema"]=="BKL046_DECAM_RECEIPT_RESPONSE_R5_V1" and row["role"]==role and
                 row["operation"]==operation and row["requestSha256"]==pin and row["approvalSha256"]==approval_pin,
                 "DECAM_RECEIPT_ACTIVATION_RESPONSE")
            return raw

        cancel()
        need(not os.path.lexists(final) and not os.path.lexists(final.with_suffix(".pending")),
             "DECAM_RECEIPT_ACTIVATION_ALREADY_USED")
        handle,image,change,begin=stack.enter_context(actuator["control_handle"](scm))
        scope={"role":role,"operation":operation,"requestSha256":pin,"approvalSha256":approval_pin}
        return activate(role_root/("activation-"+pin),service=name,commissioning=commissioning,command=command,
                        scope=scope,observe=lambda:ops["snapshot"](scm,handle),image=image,change=change,
                        start=begin,verify=verify,response=response,save=actuator["durable"],cancel=cancel)


if __name__=="__main__":
    try:
        need(len(sys.argv)==3,"DECAM_RECEIPT_ACTIVATION_ARGUMENTS")
        with console_cancellation() as cancel:
            result = main(*sys.argv[1:], cancel)
        print(json.dumps(result,sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_RECEIPT_ACTIVATION_FAILED",file=sys.stderr)
        raise SystemExit(13)
