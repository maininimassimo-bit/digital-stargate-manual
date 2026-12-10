"""Read the actual Node launcher's process identity and current Windows SID."""
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
CHANNEL=("BKL046-MARS-DECam-Canale-Controllore-R5-20261210/canale.py",
         "c131c43ff202f258da7837009c6a6ef9ff7086a64ad2a39143a0106e7afc1c7f")
TOKEN=("BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py",
       "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")


def load(spec):
    leaf,pin=spec
    path=BASE/leaf
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("DECAM_ADMIN_SESSION_IDENTITY_DEPENDENCY")
    result={"__name__":"pinned_session_identity","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),result)
    return result


def observe():
    if socket.gethostname().casefold()!="dsg-shared" or ct.windll.shell32.IsUserAnAdmin():
        raise ValueError("DECAM_ADMIN_SESSION_STANDARD_TOKEN")
    token=load(TOKEN)
    token["assert_not_impersonating"]()
    with token["primary_token"]() as handle:
        observed=token["observe"](handle)
    channel=load(CHANNEL)
    own=channel["identity"](os.getpid())
    parent=channel["identity"](os.getppid())
    if observed["session"]!=own["session"] or parent["session"]!=own["session"] or not own["session"]>0:
        raise ValueError("DECAM_ADMIN_SESSION_IDENTITY_SESSION")
    return {"launcher":parent,"userSid":observed["user"]}


if __name__=="__main__":
    try:
        if len(sys.argv)!=1:
            raise ValueError("DECAM_ADMIN_SESSION_IDENTITY_ARGS")
        print(json.dumps(observe(),sort_keys=True))
    except (OSError,ValueError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_ADMIN_SESSION_IDENTITY_FAILED",file=sys.stderr)
        raise SystemExit(13)