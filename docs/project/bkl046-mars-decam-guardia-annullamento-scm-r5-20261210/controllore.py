"""Connect one verified launcher session to the two protected DECam SCM operations."""
from base64 import b64decode
from contextlib import redirect_stdout
import ctypes as ct
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
from time import time_ns


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE=PYTHON.parent.parent/"node.exe"
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
CHANNEL=("BKL046-MARS-DECam-Canale-Controllore-R5-Scadenze-20261210/canale.py",
         "a1b0c40598e90d70cc92fef634b317676df7ff3fddcb59a026d068f89b2903eb")
ACCESS=("BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/accesso.py",
        "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b")
DEPLOY=("BKL046-MARS-DECam-Guardia-Annullamento-SCM-R5-20261210/avvia-deployment.py",
        "9cb3835473f405e83d7d876a3a9ee1354b2ab7e7af1b749725c7c245fddfdb74")
DELIVERY=("BKL046-MARS-DECam-Guardia-Annullamento-SCM-R5-20261210/consegna-protetta.py",
          "bff4c7c44142c5acb560308fb56de722818993bbe5885956616e471c166dad97")
OPERATE=("BKL046-MARS-DECam-Guardia-Annullamento-SCM-R5-20261210/avvia-scm.py",
         "c168aed21e93b15a2064eab3b442a9bb8c8a563d4fc2785d3dfe8a7f37cdd8e1")
COMPOSITION=("BKL046-MARS-DECam-Composizione-Amministrativa-R5-Avvio-20261210/verifica-amministrativa.cjs",
             "0f32b3a699ce1d810e7f9755d6af36511871e155adb95260fdaa5b6705c283a3")
HEX=re.compile("[a-f0-9]{64}")
NONCE=re.compile("[a-f0-9]{32}")
SID=re.compile("S-1-5-21-(?:[0-9]+-){3}[0-9]+")
OP="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
CONFIG={"nonce","policySha256","subjectSha256","launcher","bridge","userSid","composition"}
FIELDS={"manifestRaw":65536,"subjectRaw":16384,"arbRaw":16384,"rqRaw":16384,"enrollmentBindingRaw":16384}
CONFIG_LIMIT=184320


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    need(path.resolve(strict=True)==path,"DECAM_ADMIN_CONTROL_DEPENDENCY_PATH")
    raw=path.read_bytes()
    need(digest(raw)==pin,"DECAM_ADMIN_CONTROL_DEPENDENCY")
    return raw


def load(spec):
    leaf,pin=spec
    path=BASE/leaf
    raw=read(path,pin)
    module={"__name__":"pinned_admin_controls","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def unique(pairs):
    row=dict(pairs)
    need(len(row)==len(pairs),"DECAM_ADMIN_CONTROL_DUPLICATE")
    return row


def decode(raw):
    return json.loads(raw.decode("utf-8",errors="strict"),object_pairs_hook=unique)


def packet(value,limit):
    need(type(value) is str and len(value)<=((limit+2)//3)*4,"DECAM_ADMIN_CONTROL_PACKET")
    raw=b64decode(value,validate=True)
    need(0<len(raw)<=limit,"DECAM_ADMIN_CONTROL_PACKET")
    return raw


def configuration(raw):
    need(0<len(raw)<=CONFIG_LIMIT,"DECAM_ADMIN_CONTROL_CONFIG")
    row=decode(raw)
    need(type(row) is dict and set(row)==CONFIG and all(type(row[key]) is str and HEX.fullmatch(row[key])
         for key in ("policySha256","subjectSha256")) and type(row["nonce"]) is str and NONCE.fullmatch(row["nonce"])
         and type(row["userSid"]) is str and SID.fullmatch(row["userSid"]),"DECAM_ADMIN_CONTROL_CONFIG")
    proof=row["composition"]
    need(type(proof) is dict and set(proof)==set(FIELDS),"DECAM_ADMIN_CONTROL_COMPOSITION_FORMAT")
    for key,limit in FIELDS.items():
        packet(proof[key],limit)
    return row


def scoped_request(raw,config):
    message=decode(raw)
    need(type(message) is dict and set(message)=={"schema","chain","handoff","handoffSha256"} and
         message["schema"]=="BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1" and
         message["chain"]["subjectSha256"]==config["subjectSha256"],"DECAM_ADMIN_CONTROL_SUBJECT")
    enrollment=decode(packet(message["chain"]["enrollmentRaw"],16384))
    handoff_raw=packet(message["handoff"],32768)
    handoff=decode(handoff_raw)
    launcher=config["launcher"]
    need(digest(handoff_raw)==message["handoffSha256"] and enrollment["body"]["sessionNonce"]==config["nonce"]
         and type(handoff["scope"]["nonce"]) is str and NONCE.fullmatch(handoff["scope"]["nonce"])
         and handoff["scope"]["operation"]==OP
         and (handoff["callerPid"],handoff["callerFiletime"],handoff["scope"]["session"])==
             (launcher["pid"],launcher["creationFiletime"],launcher["session"])
         and handoff["fd3"]["ack"]["callerPid"]==launcher["pid"],"DECAM_ADMIN_CONTROL_LAUNCHER_SCOPE")
    return message["handoffSha256"]


def verify_composition(config,chain):
    source=BASE/COMPOSITION[0]
    read(source,COMPOSITION[1])
    read(NODE,NODE_PIN)
    wire=json.dumps({"composition":config["composition"],"nonce":config["nonce"],"chain":chain,
                     "scienceSubjectSha256":config["subjectSha256"]},separators=(",",":")).encode()
    need(len(wire)<=262144,"DECAM_ADMIN_COMPOSITION_LENGTH")
    env={key:value for key,value in os.environ.items() if not key.upper().startswith("NODE_")}
    child=subprocess.run([NODE,source],input=wire,capture_output=True,timeout=8,env=env)
    if child.returncode:
        label=child.stderr.decode("ascii",errors="replace").strip()
        raise ValueError(label if re.fullmatch(r"(?:DECAM_|MARS_AUTH_)[A-Z0-9_]+",label)
                         else "DECAM_ADMIN_COMPOSITION_FAILED")
    receipt=decode(child.stdout)
    need(type(receipt) is dict and set(receipt)=={"manifestSha256","compositionSubjectSha256","expiresAtMs"}
         and receipt["manifestSha256"]==digest(packet(config["composition"]["manifestRaw"],65536))
         and receipt["compositionSubjectSha256"]==digest(packet(config["composition"]["subjectRaw"],16384))
         and type(receipt["expiresAtMs"]) is int and time_ns()//1_000_000<receipt["expiresAtMs"],
         "DECAM_ADMIN_COMPOSITION_RECEIPT")
    return receipt


def bind_actions(config,*,verify_peers,verify_approval,deploy,operate,channel):
    pending=None
    active_guard=None

    def verified_peer():
        need(active_guard is not None,"DECAM_ADMIN_CONTROL_CHANNEL_GUARD")
        active_guard()
        verify_peers()

    def current(approval):
        verified_peer()
        need(time_ns()//1_000_000<approval["expiresAtMs"],"DECAM_ADMIN_COMPOSITION_ENROLLMENT_EXPIRED")

    def sign(raw,policy):
        nonlocal pending
        verified_peer()
        need(pending is None and policy==config["policySha256"],"DECAM_ADMIN_CONTROL_ORDER")
        handoff_pin=scoped_request(raw,config)
        chain=decode(raw)["chain"]
        approval=verify_approval(config,chain)
        current(approval)
        receipt,response=deploy(raw,policy,verify_caller=lambda:current(approval))
        current(approval)
        result=decode(response)
        need(result["handoffSha256"]==handoff_pin,"DECAM_ADMIN_CONTROL_HANDOFF")
        pending=handoff_pin,result["jobFileSha256"],chain,approval
        return receipt,response

    def start(job,handoff):
        verified_peer()
        need(pending is not None and pending[:2]==(digest(handoff),digest(job)),
             "DECAM_ADMIN_CONTROL_OPERATOR_SCOPE")
        need(verify_approval(config,pending[2])==pending[3],"DECAM_ADMIN_COMPOSITION_DRIFT")
        approval=pending[3]
        current(approval)
        reply=operate(job,handoff,verify_caller=lambda:current(approval))
        current(approval)
        return reply

    dispatch=channel["role_dispatch"](config["subjectSha256"],config["policySha256"],sign,start)

    def handle(raw,guard):
        nonlocal active_guard
        need(callable(guard) and active_guard is None,"DECAM_ADMIN_CONTROL_CHANNEL_GUARD")
        active_guard=guard
        try:
            return dispatch(raw)
        finally:
            active_guard=None

    return handle


def verify_role():
    need(socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin()
         and Path(sys.executable)==PYTHON,"DECAM_ADMIN_CONTROL_ADMIN_CONTEXT")
    read(PYTHON,PYTHON_PIN)
    read(NODE,NODE_PIN)


def production(config,ready):
    verify_role()
    channel,access,deployment,delivery,operator=map(load,(CHANNEL,ACCESS,DEPLOY,DELIVERY,OPERATE))
    server=channel["identity"](os.getpid())
    bridge,launcher=config["bridge"],config["launcher"]
    channel["check_context"](config["nonce"],bridge,server)
    channel["check_context"](config["nonce"],launcher,server)
    need(Path(launcher["exe"])==NODE and launcher["imageSha256"]==NODE_PIN and
         Path(bridge["exe"])==PYTHON and bridge["imageSha256"]==PYTHON_PIN,"DECAM_ADMIN_CONTROL_EXECUTABLE")

    def verify_peers():
        need(channel["identity"](launcher["pid"])==launcher and channel["identity"](bridge["pid"])==bridge and
             access["process_tree"]().get(bridge["pid"],(None,None))[1]==launcher["pid"],
             "DECAM_ADMIN_CONTROL_PROCESS_RELATION")

    def operate(job,handoff,*,verify_caller):
        verify_caller()
        root=delivery["INSTALLATION"]
        with delivery["retained"](root):
            with tempfile.TemporaryDirectory(prefix=".operator-input-",dir=root) as temporary:
                job_path,handoff_path=(Path(temporary)/leaf for leaf in ("job.json","handoff.json"))
                delivery["exclusive_write"](job_path,job)
                delivery["exclusive_write"](handoff_path,handoff)
                staged=delivery["protected_deliver"](job_path,handoff_path,verify_caller=verify_caller)
        need(staged["jobFileSha256"]==digest(job) and staged["handoffSha256"]==digest(handoff),
             "DECAM_ADMIN_CONTROL_OPERATOR_STAGING")
        body=StringIO()
        with redirect_stdout(body):
            operator["main"](digest(job),digest(handoff),verify_caller=verify_caller)
        return decode(body.getvalue().encode("utf-8"))

    verify_peers()
    handler=bind_actions(config,verify_peers=verify_peers,verify_approval=verify_composition,deploy=deployment["run_protected"],
                         operate=operate,channel=channel)
    channel["serve"](nonce=config["nonce"],client=bridge,server=server,user_sid=config["userSid"],
                     handle_action=handler,ready=lambda:ready(server))


if __name__=="__main__":
    try:
        verify_role()
        need(len(sys.argv)==1,"DECAM_ADMIN_CONTROL_ARGUMENTS")
        cfg=configuration(sys.stdin.buffer.read(CONFIG_LIMIT+1))
        production(cfg,lambda server:print(json.dumps({"ready":server},sort_keys=True),flush=True))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_ADMIN_CONTROL_FAILED",file=sys.stderr)
        raise SystemExit(13)
