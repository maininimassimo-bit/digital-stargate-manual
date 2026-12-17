"""Use the published Windows own-process bridge for one authorized receipt request."""
from base64 import b64encode
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys


ROOT=Path(__file__).resolve().parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/receipt-r5")
ENTRY=INSTALL/"BKL046-MARS-DECam-Custodia-Firme-R5-20261210/servizio.py"
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SCM=PYTHON.parent.parent/"service_scm.py"
SCM_PIN="853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
WORKER=(ROOT.parent/"BKL046-MARS-DECam-Dispatch-Ricevute-R5-20261210/emissione.cjs",
        "ded70454cc3337b661db5a2ac951ddf439e6f6baa709f79521a6ce9f9d97a5c8")
ROLE=(ROOT.parent/"BKL046-MARS-DECam-Custodia-Firme-R5-20261210/ruolo.py",
      "71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b")
TOKEN=(ROOT.parent/"BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py",
       "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
STABLE=(ROOT.parent/"BKL046-MARS-DECam-Pacchetto-SCM-R5-Scadenze-20261210/controllo.py",
        "371aed5773c24f01daddc720cc5f0abcfdd2c7f545726edef641f66a9b123dbb")
RETAIN=(ROOT.parent/"BKL046-MARS-DECam-Consegna-SCM-R5-20261210/consegna-protetta.py",
        "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06")
TRUST=(ROOT.parent/"BKL046-MARS-DECam-Servizio-Verdetti-R5-20261210/osservazione.py",
       "eeaad1a0fec6eab7ff3a5ac2a8303ac348c68b2b207a83ba7aa88eb81632cd12")
MAX_REQUEST=262144
MAX_RESPONSE=262144


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path,pin):
    need(path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1,
         "DECAM_RECEIPT_SERVICE_PATH")
    raw=path.read_bytes()
    need(digest(raw)==pin,"DECAM_RECEIPT_SERVICE_PIN")
    return raw


def load(spec):
    path,pin=spec
    module={"__name__":"pinned_receipt_service","__file__":str(path)}
    exec(compile(checked(path,pin),str(path),"exec"),module)
    return module


def decode(raw):
    def unique(rows):
        result=dict(rows)
        need(len(result)==len(rows),"DECAM_RECEIPT_SERVICE_DUPLICATE")
        return result
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)


def workload(stop,*,root,role,request_pin,stable,retain,observe_attestation,invoke):
    role_root=root/"roles"/role
    inbox,approved,outbox,consumed=(role_root/name for name in ("inbox","approved","outbox","consumed"))
    request,approval,final=(node/(request_pin+".json") for node in (inbox,approved,outbox))
    pending=final.with_suffix(".pending")
    with ExitStack() as stack:
        fences=[stack.enter_context(retain(point))[1] for point in (role_root,inbox,approved,outbox,consumed)]
        need(not os.path.lexists(final) and not os.path.lexists(pending),"DECAM_RECEIPT_SERVICE_COMPLETED_OR_PENDING")
        request_record,approval_record=stable(request,MAX_REQUEST),stable(approval,8192)
        request_raw,approval_raw=request_record[0],approval_record[0]
        approval_pin=digest(approval_raw)
        need(digest(request_raw)==request_pin,"DECAM_RECEIPT_SERVICE_REQUEST_PIN")
        command,review=decode(request_raw),decode(approval_raw)
        need(command.get("schema")=="BKL046_DECAM_RECEIPT_REQUEST_R5_V1" and command.get("role")==role and
             review.get("schema")=="BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1" and review.get("role")==role and
             review.get("operation")==command.get("operation") and review.get("requestSha256")==request_pin,
             "DECAM_RECEIPT_SERVICE_AUTHORIZATION")

        def verify():
            need(not stop.is_set() and stable(request,MAX_REQUEST)==request_record and
                 stable(approval,8192)==approval_record,"DECAM_RECEIPT_SERVICE_INPUT_DRIFT")
            for fence in fences:
                fence()

        verify()
        observed=observe_attestation()
        need(observed.get("status")=="ATTESTED" and observed.get("trustSha256")==
             "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906",
             "DECAM_RECEIPT_SERVICE_ATTESTATION")
        verify()
        policy=observed.get("reviewPolicySha256")
        if role in ("arb","rq"):
            need(type(policy) is str and len(policy)==64 and all(ch in "0123456789abcdef" for ch in policy),
                 "DECAM_REVIEW_GATE_POLICY_UNATTESTED")
        packet={"servicePid":os.getpid(),"requestSha256":request_pin,"approvalSha256":approval_pin,
                "reviewPolicySha256":policy,
                "request":b64encode(request_raw).decode(),"approval":b64encode(approval_raw).decode()}
        response=invoke(json.dumps(packet,separators=(",",":")).encode())
        verify()
        need(type(response) is bytes and 0<len(response)<=MAX_RESPONSE,"DECAM_RECEIPT_SERVICE_RESPONSE")
        row=decode(response)
        need(set(row)=={"schema","role","operation","requestSha256","approvalSha256","result"} and
             row["schema"]=="BKL046_DECAM_RECEIPT_RESPONSE_R5_V1" and row["role"]==role and
             row["operation"]==command["operation"] and row["requestSha256"]==request_pin and
             row["approvalSha256"]==approval_pin and type(row["result"]) is dict,
             "DECAM_RECEIPT_SERVICE_RESPONSE_SCOPE")
        with pending.open("xb") as stream:
            stream.write(response)
            stream.flush()
            os.fsync(stream.fileno())
        expected=stable(pending,MAX_RESPONSE)
        need(expected[0]==response and not os.path.lexists(final),"DECAM_RECEIPT_SERVICE_OUTPUT")
        verify()
        pending.rename(final)
        verify()
        need(stable(final,MAX_RESPONSE)==expected,"DECAM_RECEIPT_SERVICE_OUTPUT")
    stop.set()


def invoke(raw):
    checked(NODE,NODE_PIN)
    checked(*WORKER)
    env={key:value for key,value in os.environ.items() if not key.upper().startswith("NODE_")}
    run=subprocess.run([NODE,WORKER[0]],input=raw,capture_output=True,timeout=60,env=env,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    need(run.returncode==0,"DECAM_RECEIPT_SERVICE_WORKER")
    return run.stdout


def main(role,request_pin):
    guard=load(ROLE)
    guard["image_path"](role,request_pin)
    need(socket.gethostname().casefold()=="dsg-shared" and Path(sys.executable)==PYTHON
         and Path(__file__).resolve()==ENTRY,"DECAM_RECEIPT_SERVICE_CONTEXT")
    checked(PYTHON,PYTHON_PIN)
    name,sid,_=guard["ROLES"][role]
    token=load(TOKEN)
    token["assert_not_impersonating"]()
    session=w.DWORD()
    if not token["process_session"](os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    with token["primary_token"]() as handle:
        guard["validate_token"](token["observe"](handle),sid,session.value)
    scm=load((SCM,SCM_PIN))
    scm["NAME"]=name

    def prepare():
        return lambda stop:workload(stop,root=INSTALL,role=role,request_pin=request_pin,
             stable=load(STABLE)["stable"],retain=load(RETAIN)["retained"],
             observe_attestation=load(TRUST)["live"],invoke=invoke)
    return scm["dispatch"](prepare)


if __name__=="__main__":
    try:
        need(len(sys.argv)==3,"DECAM_RECEIPT_SERVICE_ARGUMENTS")
        raise SystemExit(main(*sys.argv[1:]))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_RECEIPT_SERVICE_FAILED",file=sys.stderr)
        raise SystemExit(13)
