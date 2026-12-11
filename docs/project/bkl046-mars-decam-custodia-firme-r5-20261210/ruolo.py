"""Verify the role-specific receipt dispatcher and restricted Windows token."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import sys


ROOT=Path(__file__).resolve().parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/receipt-r5")
ENTRY=INSTALL/"BKL046-MARS-DECam-Custodia-Firme-R5-20261210/servizio.py"
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
HASH=re.compile("[a-f0-9]{64}")
ROLES={
    "arb":("DSGDecamV4Arb","S-1-5-80-2107307969-1249070866-417315868-676651946-3192977956",
           "5e02f830670938355fe702f9b8332167b4e48b2d2a9c2ab566762d4e6ffb55e9"),
    "rq":("DSGDecamV4Rq","S-1-5-80-1943168923-1566456302-1074728005-3294900435-1105372377",
          "db319b2c3fa1583b7e2c0c7c92327cfe5025468249ad2f595620b5399f89e4b2"),
    "deployment":("DSGDecamV4Deployment","S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561",
                  "e52efb27fc2d0a3eba909376d457b6b87bba71a9eccab4eab74cd3c311a591ed"),
    "operator":("DSGDecamV4Operator","S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362",
                "9091d6383ca1a4af739fa16bebcc18f4b62223e2c7a40607684a9396e5f1570c"),
}
TOKEN=("BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py",
       "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
ACCESS=("BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/accesso.py",
        "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b")
SCM=("BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py",
     "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def load(spec):
    name,pin=spec
    path=ROOT.parent/name
    need(path.resolve(strict=True)==path,"DECAM_RECEIPT_ROLE_PATH")
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"DECAM_RECEIPT_ROLE_DEPENDENCY")
    module={"__name__":"pinned_receipt_guard","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def image_path(role,request):
    need(role in ROLES and HASH.fullmatch(request),"DECAM_RECEIPT_ROLE_SCOPE")
    return f'"{PYTHON}" -I -S -B "{ENTRY}" {role} {request}'


def validate_token(row,sid,session):
    need(session==row["session"]==0 and row["type"]==1 and row["user"]==sid and
         row["restricted"] is True and sid in row["restrictedSids"],"DECAM_RECEIPT_ROLE_TOKEN")


def main(role,pid,request):
    command=image_path(role,request)
    need(socket.gethostname().casefold()=="dsg-shared" and Path(sys.executable)==PYTHON
         and type(pid) is int and 0<pid<=0xffffffff,"DECAM_RECEIPT_ROLE_CONTEXT")
    name,sid,commissioning=ROLES[role]
    token=load(TOKEN)
    token["assert_not_impersonating"]()
    session=w.DWORD()
    if not token["process_session"](os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    with token["primary_token"]() as handle:
        validate_token(token["observe"](handle),sid,session.value)
    need(ROOT.parent==INSTALL,"DECAM_RECEIPT_ROLE_LOCATION")
    access=load(ACCESS)
    node=os.getppid()
    scm=load(SCM)
    scm.update(NAME=name,ACCOUNT="NT SERVICE\\"+name,COMMISSIONING=commissioning)
    image_pin=sha256(command.encode("utf-8")).hexdigest()
    with scm["retain"](image_pin,pid) as verify:
        need(access["process_tree"]().get(node,(None,None))[1]==pid,"DECAM_RECEIPT_ROLE_PARENT")
        verify()
        return {"role":role,"service":name,"servicePid":pid,"callerPid":node,"sid":sid,
                "session":0,"restricted":True,"requestSha256":request}


if __name__=="__main__":
    try:
        need(len(sys.argv)==4,"DECAM_RECEIPT_ROLE_SCOPE")
        print(json.dumps(main(sys.argv[1],int(sys.argv[2]),sys.argv[3]),sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_RECEIPT_ROLE_FAILED",file=sys.stderr)
        raise SystemExit(13)
