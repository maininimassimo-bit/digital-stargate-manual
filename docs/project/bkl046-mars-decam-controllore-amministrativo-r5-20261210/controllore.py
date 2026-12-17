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
import sys
import tempfile


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE=PYTHON.parent.parent/"node.exe"
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
GH_PIN="77437defc10c5cf35ca0d25d626d58a5210de8ad10bf270c02df4630754bcd69"
CHANNEL=("BKL046-MARS-DECam-Canale-Controllore-R5-20261210/canale.py",
         "c131c43ff202f258da7837009c6a6ef9ff7086a64ad2a39143a0106e7afc1c7f")
ACCESS=("BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/accesso.py",
        "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b")
DEPLOY=("BKL046-MARS-DECam-Avvio-Deployment-R5-20261210/avvia-deployment.py",
        "12e4804b31ca972b935635dc22b844555119ba772c667dbeab4cae27ec4b37a1")
DELIVERY=("BKL046-MARS-DECam-Consegna-SCM-R5-20261210/consegna-protetta.py",
          "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06")
OPERATE=("BKL046-MARS-DECam-Avvio-SCM-R5-20261210/avvia-scm.py",
         "aa5502d7da67a4061ac2ffc383b99edeb2280a3f9558a53ec47d3000f64c32c5")
HEX=re.compile("[a-f0-9]{64}")
NONCE=re.compile("[a-f0-9]{32}")
SID=re.compile("S-1-5-21-(?:[0-9]+-){3}[0-9]+")
OP="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
CONFIG={"nonce","policySha256","subjectSha256","launcher","bridge","userSid"}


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
    need(0<len(raw)<=8192,"DECAM_ADMIN_CONTROL_CONFIG")
    row=decode(raw)
    need(type(row) is dict and set(row)==CONFIG and all(type(row[key]) is str and HEX.fullmatch(row[key])
         for key in ("policySha256","subjectSha256")) and type(row["nonce"]) is str and NONCE.fullmatch(row["nonce"])
         and type(row["userSid"]) is str and SID.fullmatch(row["userSid"]),"DECAM_ADMIN_CONTROL_CONFIG")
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


def bind_actions(config,*,verify_peers,deploy,operate,channel):
    pending=None

    def sign(raw,policy):
        nonlocal pending
        verify_peers()
        need(pending is None and policy==config["policySha256"],"DECAM_ADMIN_CONTROL_ORDER")
        handoff_pin=scoped_request(raw,config)
        receipt,response=deploy(raw,policy)
        verify_peers()
        result=decode(response)
        need(result["handoffSha256"]==handoff_pin,"DECAM_ADMIN_CONTROL_HANDOFF")
        pending=handoff_pin,result["jobFileSha256"]
        return receipt,response

    def start(job,handoff):
        verify_peers()
        need(pending==(digest(handoff),digest(job)),"DECAM_ADMIN_CONTROL_OPERATOR_SCOPE")
        reply=operate(job,handoff)
        verify_peers()
        return reply

    return channel["role_dispatch"](config["subjectSha256"],config["policySha256"],sign,start)


def verify_role():
    need(socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin()
         and Path(sys.executable)==PYTHON,"DECAM_ADMIN_CONTROL_ADMIN_CONTEXT")
    read(PYTHON,PYTHON_PIN)
    read(NODE,NODE_PIN)


def production(gh,config,ready):
    verify_role()
    read(gh,GH_PIN)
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

    def operate(job,handoff):
        root=delivery["INSTALLATION"]
        with delivery["retained"](root):
            with tempfile.TemporaryDirectory(prefix=".operator-input-",dir=root) as temporary:
                job_path,handoff_path=(Path(temporary)/leaf for leaf in ("job.json","handoff.json"))
                delivery["exclusive_write"](job_path,job)
                delivery["exclusive_write"](handoff_path,handoff)
                staged=delivery["protected_deliver"](job_path,handoff_path,gh)
        need(staged["jobFileSha256"]==digest(job) and staged["handoffSha256"]==digest(handoff),
             "DECAM_ADMIN_CONTROL_OPERATOR_STAGING")
        body=StringIO()
        with redirect_stdout(body):
            operator["main"](digest(job),digest(handoff),gh)
        return decode(body.getvalue().encode("utf-8"))

    verify_peers()
    handler=bind_actions(config,verify_peers=verify_peers,deploy=deployment["run_protected"],
                         operate=operate,channel=channel)
    channel["serve"](nonce=config["nonce"],client=bridge,server=server,user_sid=config["userSid"],
                     handle_action=handler,ready=lambda:ready(server))


if __name__=="__main__":
    try:
        verify_role()
        need(len(sys.argv)==2,"DECAM_ADMIN_CONTROL_ARGUMENTS")
        gh=Path(sys.argv[1])
        cfg=configuration(sys.stdin.buffer.read(8193))
        production(gh,cfg,lambda server:print(json.dumps({"ready":server},sort_keys=True),flush=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_ADMIN_CONTROL_FAILED",file=sys.stderr)
        raise SystemExit(13)