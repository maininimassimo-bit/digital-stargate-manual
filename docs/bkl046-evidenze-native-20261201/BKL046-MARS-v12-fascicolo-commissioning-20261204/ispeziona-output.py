from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
from socket import gethostname
import sys
import winreg

INSTALL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
TRANSITION=Path("C:/Program Files/DSG-MARS-PJSR-Transition")
MODULES=Path("O:/BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465/payload")
CUSTODY="35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0"
SCM="d12b2e4db9adddcb0417e16226e89338bf90f4f9b61dfdcca0e5021de13e4650"
SCOPE="fe07f35f-ab77-430a-87b7-a529f2187768"
ACTIVE="dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"
ORIGINAL="628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4"
CONFIG="1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd"
BOOT_KEY=r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters"
LEAVES=("bootstrap.dpapi.json","bootstrap-completed.json")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def module(leaf,pin):
    path=MODULES/leaf
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"SCM_INSPECTION_MODULE")
    namespace={"__file__":str(path),"__name__":"read_only_scm_inventory"}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace


def states(output,custody,stack):
    # Hold the directory against rename and inspect the two names only. Do not read the blob.
    _,directory_id=stack.enter_context(custody["hold"](output,True,0x81,3))
    records={}
    for leaf in LEAVES:
        try:
            _,identity=stack.enter_context(custody["hold"](output/leaf,False,0x80,1))
        except FileNotFoundError as error:
            need(error.winerror==2,"SCM_INSPECTION_LEAF_SCOPE")
            records[leaf]={"present":False}
        else:
            records[leaf]={"present":True,"identity":[str(x) for x in identity]}
    return [str(x) for x in directory_id],records


def boot_id():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,BOOT_KEY) as key:
        return winreg.QueryValueEx(key,"BootId")[0]


def inspect():
    need(gethostname().upper()=="DSG-SHARED","SCM_INSPECTION_HOST")
    need(ctypes.windll.shell32.IsUserAnAdmin(),"SCM_INSPECTION_ELEVATED_READ_REQUIRED")
    custody=module("custodia_r4.py",CUSTODY)
    scm=module("osserva-servizio.py",SCM)
    before=scm["service_status"]("DSGMarsPjsrIssuer")
    installed=scm["configuration"]()
    need(before["state"]==1 and before["pid"]==0 and boot_id()==24 and
         installed["ImagePath"].endswith(" "+CONFIG),"SCM_INSPECTION_STOPPED_SCOPE")
    pins={"active.json":ACTIVE,f"{SCOPE}-acquired.json":ACTIVE,f"{SCOPE}-original.json":ORIGINAL}
    with ExitStack() as stack:
        for folder in (Path("C:/"),INSTALL.parent,TRANSITION,INSTALL):
            stack.enter_context(custody["hold"](folder,True,0x81,3))
        stack.enter_context(custody["hold"](TRANSITION/"transition.lock",False,0x80,0))
        guard=stack.enter_context(custody["retained_scope"](custody["STATE"],custody["STATE_ID"],custody["LOCK_ID"],pins,SCOPE))
        output=INSTALL/"bootstrap-output"
        folder_id,files=states(output,custody,stack)
        with ExitStack() as verification:
            reread=states(output,custody,verification)
        need(reread==(folder_id,files),"SCM_INSPECTION_OUTPUT_CHANGED")
        need(guard()==ACTIVE and boot_id()==24 and installed==scm["configuration"]() and
             before==scm["service_status"]("DSGMarsPjsrIssuer"),"SCM_INSPECTION_STATE_CHANGED")
    return {"schema":"BKL046_MARS_V12_BOOTSTRAP_STATUS_V1","reservation":SCOPE,"bootId":24,
            "bootstrapDirectoryIdentity":folder_id,"records":files,
            "expectedOutputLeavesAbsent":all(not row["present"] for row in files.values()),
            "serviceStopped":True,"currentConfigurationSha256":CONFIG,
            "privateBlobRead":False,"serviceStarted":False,"registryWritten":False,"authorizesDeployment":False}


if __name__=="__main__":
    print(json.dumps(inspect(),indent=2,sort_keys=True))