"""Read the actual R4 state and verify its two live Windows process identities."""
import json
from pathlib import Path
import runpy
import sys
from hashlib import sha256

GUARD="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"

def require(ok, label):
    if not ok:
        raise ValueError(label)

def observe(code,state,context):
    require(sha256(code.read_bytes()).hexdigest()==GUARD,"COORDINATOR_PIN")
    r4=runpy.run_path(str(code))
    require(state.is_absolute() and state.name=="state-replica" and state!=r4["STATE"],"ISOLATED_ROOT")
    active=state/"active.json"
    res=context["reservation"]
    require(res and all(ch in "0123456789abcdef-" for ch in res) and len(res)==36,"RESERVATION_ID")
    acquired=state/(res+"-acquired.json")
    original=state/(res+"-original.json")
    released=state/(res+"-released.json")
    active_raw=active.read_bytes()
    original_raw=original.read_bytes()
    require(active_raw==acquired.read_bytes() and not released.exists(),"RETAINED_RECORDS")
    a=json.loads(active_raw)
    o=json.loads(original_raw)
    require(a["reservation"]==res and a["milestone"]=="BKL-046" and
            a["operation"]=="BKL046_VARIABLE15_STORAGE_REPLICA_001" and
            a["coordinatorPid"]==context["guardianPid"],"ACTIVE_IDENTITY")
    require(o==dict(pid=context["pid"],creationFiletime=int(context["creationFiletime"]),
                    callerPid=context["callerPid"]),"ORIGINAL_IDENTITY")
    handles=[]
    try:
        for pid,expected in ((context["guardianPid"],context["guardianCreationFiletime"]),
                              (context["pid"],context["creationFiletime"])):
            handle=r4["OriginalProcess"](pid,context["callerPid"],0)
            handles.append(handle)
            require(str(handle.identity["creationFiletime"])==expected,"PROCESS_CREATION_TIME")
        require(active.read_bytes()==active_raw and acquired.read_bytes()==active_raw and
                original.read_bytes()==original_raw and not released.exists(),"RECORDS_MOVED")
    finally:
        for handle in reversed(handles):
            handle.close()
    return {key:context[key] for key in ("requestId","reservation","subjectSha256","admissionBindingSha256",
                                        "pid","creationFiletime","inputManifestSha256")}

if __name__=="__main__":
    code,state,ctx=map(Path,sys.argv[1:])
    try:
        print(json.dumps(observe(code,state,json.loads(ctx.read_bytes()))))
    except (OSError,ValueError,RuntimeError,KeyError):
        sys.exit(12)
