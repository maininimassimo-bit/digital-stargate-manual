from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

root=Path(__file__).parent
mod=runpy.run_path(str(root/"verifica.py"))
libs=mod["load"]()
adapter,deps=libs
ticket,r4,dq,package=deps
archive=root.parent/"BKL046-NGC288-riscontro-lettura-fits-20261205/pacchetto-candidato.zip"
scope=ticket["fixtures"](({"OPERATION":adapter["OPERATION"]},r4,(None,dq)),None,None)
scope.pop("target")
scope.pop("stage_pin")
scope["archive"]=archive
packet=adapter["issue"](deps,**scope)
ticket_raw=dq["encode"](packet)
pin=sha256(ticket_raw).hexdigest()
with ZipFile(archive) as z:
    planes=dq["decode"](z.read("sonda/plan.json"))["planes"]
matches={}
for leaf,plan in planes.items():
    span=max(plan["data"])-min(plan["data"])
    alternative={"orientation":"direct","constant":span==0}
    if span:
        alternative|={"gain":.25,"intercept":0,"maxPhysicalResidual":0,
                      "tolerance":.249 if plan["bitpix"]>0 else max(1e-10,span*2e-6)}
    else:
        alternative["observed"]=1
    matches[leaf]={"decodedBits":64,"decodedReal":True,"alternatives":[alternative]}
obs={"schema":"BKL046_NGC288_FITS_READ_OBSERVATION_V1","verified":sorted(matches),"rejected":[],
     "matches":matches,"commonOrientations":["direct"],"consistent":True}
proc=packet["process"]
base={"schema":"BKL046_NGC288_CONSOLE_CAPTURE_V1","mode":"REPLICA","reservation":packet["frame"]["reservation"],
      "operation":packet["frame"]["operation"],"ticketSha256":pin,"pid":proc["pid"],"session":proc["session"],
      "creationFiletime":proc["creationFiletime"],"observedFiletime":str(int(proc["creationFiletime"])+100)}

def console(observation):
    return b"fixture line\n"+mod["PREFIX"]+r4["canonical"](observation)+b"\n"

def replay(observation=obs,text=None,changes=None):
    raw=console(observation) if text is None else text
    meta=base|{"consoleSha256":sha256(raw).hexdigest()}|(changes or {})
    return mod["evaluate"](libs,ticket_raw=ticket_raw,ticket_pin=pin,capture_meta=meta,console_raw=raw,**scope)

positive=replay()
if not positive["consoleSupportsReading"] or positive["nativeObserved"] or positive["authorizesScience"]:
    raise ValueError("Replica positive scope differs")
refused=deepcopy(obs)
leaf=sorted(matches)[0]
refused["verified"].remove(leaf)
refused["matches"].pop(leaf)
refused["rejected"].append({"leaf":leaf,"error":"NO_AFFINE_SAMPLE_MAPPING"})
refused["consistent"]=False
failure=replay(refused)
if failure["consoleSupportsReading"] or failure["nativeObserved"]:
    raise ValueError("Legitimate failed witness was promoted")

cases={}
def rejected(name,action,expected):
    try:
        action()
    except ValueError as exc:
        if str(exc)!=expected:
            raise RuntimeError(f"{name}: unexpected rejection {exc}") from exc
        cases[name]=expected
    else:
        raise RuntimeError(f"{name}: missing rejection")

bad=deepcopy(refused)
bad["consistent"]=True
rejected("falseSuccess",lambda:replay(bad),"NGC288_CONSOLE_FALSE_PASS")
bad=deepcopy(obs)
bad["commonOrientations"]=["flip-y"]
rejected("wrongOrientation",lambda:replay(bad),"NGC288_GLOBAL_ORIENTATION")
bad=deepcopy(obs)
altered=next(name for name,v in bad["matches"].items() if not v["alternatives"][0]["constant"])
bad["matches"][altered]["alternatives"][0]["maxPhysicalResidual"]=999
rejected("outOfBoundSample",lambda:replay(bad),"NGC288_AFFINE_SAMPLE_LIMIT")
rejected("spoofedPid",lambda:replay(changes={"pid":800}),"NGC288_CONSOLE_IDENTITY")
rejected("otherSession",lambda:replay(changes={"session":8}),"NGC288_CONSOLE_IDENTITY")
rejected("captureBeforeStart",lambda:replay(changes={"observedFiletime":str(int(proc["creationFiletime"])-1)}),"NGC288_CONSOLE_TIMELINE")
rejected("replicaAsNative",lambda:replay(changes={"mode":"NATIVE_READER_WITNESS"}),"NGC288_CONSOLE_IDENTITY")
rejected("differentConsoleHash",lambda:replay(changes={"consoleSha256":"0"*64}),"NGC288_CONSOLE_IDENTITY")
rejected("duplicateMarker",lambda:replay(text=console(obs)*2),"NGC288_CONSOLE_MARKER")
rejected("missingMarker",lambda:replay(text=b"no witness\n"),"NGC288_CONSOLE_MARKER")
result={"schema":"BKL046_NGC288_FITS_BOUND_CONSOLE_OFFLINE_V1","cases":cases,
        "validFailureRetained":True,"positiveReplicaSha256":sha256(dq["encode"](positive)).hexdigest(),
        "R4AdmissionRequested":False,"pixInsightExecuted":False}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
