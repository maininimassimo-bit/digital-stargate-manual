"""Confirm the restricted DECam deployment signer and its SCM parent."""

import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import sys


HERE = Path(__file__).resolve().parent
SID = "S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561"
SERVICE = "DSGDecamV4Deployment"
COMMISSIONING = "e52efb27fc2d0a3eba909376d457b6b87bba71a9eccab4eab74cd3c311a591ed"
PIN = re.compile("[a-f0-9]{64}")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def load(relative, pin):
    path = HERE.parent / relative
    raw = path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"DECAM_DEPLOYMENT_GUARD_DEPENDENCY")
    result = {"__file__":str(path),"__name__":"pinned_deployment_guard"}
    exec(compile(raw,str(path),"exec"),result)
    return result


def verify_role(row, observed_session):
    need(observed_session==row["session"]==0 and row["type"]==1 and
         row["user"]==SID and row["restricted"] is True and SID in row["restrictedSids"],
         "DECAM_DEPLOYMENT_GUARD_TOKEN")


def main(service_pid, image_pin):
    need(socket.gethostname().casefold()=="dsg-shared" and type(service_pid) is int and
         0<service_pid<=0xffffffff and PIN.fullmatch(image_pin) and image_pin!=COMMISSIONING,
         "DECAM_DEPLOYMENT_GUARD_CONTEXT")
    token = load("BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py",
                 "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
    token["assert_not_impersonating"]()
    session = w.DWORD()
    if not token["process_session"](os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    with token["primary_token"]() as handle:
        verify_role(token["observe"](handle),session.value)
    access = load("BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/accesso.py",
                  "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b")
    node_pid = os.getppid()
    tree = access["process_tree"]()
    need(tree.get(node_pid,(None,None))[1]==service_pid,"DECAM_DEPLOYMENT_GUARD_PARENT")
    scm = load("BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py",
               "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")
    scm.update(NAME=SERVICE,ACCOUNT="NT SERVICE\\"+SERVICE,COMMISSIONING=COMMISSIONING)
    with scm["retain"](image_pin,service_pid) as recheck:
        need(access["process_tree"]().get(node_pid,(None,None))[1]==service_pid,"DECAM_DEPLOYMENT_GUARD_PARENT")
        recheck()
        return {"service":SERVICE,"pid":service_pid,"callerPid":node_pid,"session":0,
                "restricted":True,"imagePathSha256":image_pin}


if __name__ == "__main__":
    try:
        assert len(sys.argv)==3
        print(json.dumps(main(int(sys.argv[1]),sys.argv[2]),sort_keys=True))
    except (OSError,ValueError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_DEPLOYMENT_GUARD_WINDOWS",file=sys.stderr)
        raise SystemExit(13)
