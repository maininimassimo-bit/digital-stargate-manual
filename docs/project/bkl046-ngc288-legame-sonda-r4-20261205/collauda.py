from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

root=Path(__file__).parent
mod=runpy.run_path(str(root/"lega.py"))
libs=mod["load"]()
ticket,r4,dq,package=libs
archive=root.parent/"BKL046-NGC288-riscontro-lettura-fits-20261205/pacchetto-candidato.zip"
scope=ticket["fixtures"](({"OPERATION":mod["OPERATION"]},r4,(None,dq)),None,None)
scope.pop("target")
scope.pop("stage_pin")
scope["archive"]=archive
positive=mod["issue"](libs,**scope)
packet=dq["encode"](positive)
pin=sha256(packet).hexdigest()
if mod["check"](libs,packet,pin,**scope)!=positive or positive["authorizesRelease"] or positive["admissionEstablishedByThisTool"]:
    raise ValueError("Positive ticket roundtrip differs")

cases={}
def rejected(name,action,reason):
    try:
        action()
    except ValueError as exc:
        if str(exc)!=reason:
            raise RuntimeError(f"{name}: unexpected rejection {exc}") from exc
        cases[name]=reason
    else:
        raise RuntimeError(f"{name}: missing rejection")

def attempt(**changes):
    return mod["issue"](libs,**(scope|changes))

with tempfile.TemporaryDirectory(prefix="NGC288-ticket-test-") as work:
    rewritten=Path(work)/"same-members-extra-bytes.zip"
    rewritten.write_bytes(archive.read_bytes()+b"outside archive")
    rejected("differentBundleBytes",lambda:attempt(archive=rewritten),"NGC288_BUNDLE_PIN")
    rejected("frameChanged",lambda:attempt(frame=scope["frame"]|{"pid":800}),"TICKET_FRAME")
    rejected("reusedProcess",lambda:attempt(handle=scope["handle"]|{"sameOriginalPopenAndHandle":False}),"UNTRUSTED_NATIVE_HANDLE")
    rejected("closedProcess",lambda:attempt(handle=scope["handle"]|{"popenExitAfter":0}),"TICKET_RUNNING_PROCESS")
    rejected("alreadyReleased",lambda:attempt(released_raw=b"test"),"NGC288_ALREADY_RELEASED")
    rejected("scientificMode",lambda:attempt(mode="NATIVE_SCIENCE"),"NGC288_WITNESS_MODE")
    changed=scope|{"handle":scope["handle"]|{"session":3}}
    rejected("otherWindowsSession",lambda:mod["check"](libs,packet,pin,**changed),"NGC288_TICKET_SCOPE_CHANGED")
    rejected("retaggedReplica",lambda:mod["check"](libs,packet,pin,**(scope|{"mode":"NATIVE_READER_WITNESS"})),"NGC288_TICKET_SCOPE_CHANGED")
    rejected("tamperedTicket",lambda:mod["check"](libs,packet+b" ",pin,**scope),"NGC288_TICKET_BYTES_CHANGED")

state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
active=(state/"active.json").read_bytes()
value=dq["decode"](active)
reservation=value["reservation"]
acquired=(state/f"{reservation}-acquired.json").read_bytes()
original=(state/f"{reservation}-original.json").read_bytes()
rejected("canonicalRetainedMARS",lambda:attempt(records=(active,acquired,original)),
         "TICKET_RESERVATION_RETAINED_OR_INVALID")
if (state/"active.json").read_bytes()!=active:
    raise ValueError("Canonical record changed during test")
result={"schema":"BKL046_NGC288_FITS_R4_BINDING_OFFLINE_V1","replicaTicketSha256":pin,
        "retainedReservation":reservation,"retainedActiveSha256":sha256(active).hexdigest(),
        "cases":cases,"R4AdmissionRequested":False,"pixInsightExecuted":False}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
