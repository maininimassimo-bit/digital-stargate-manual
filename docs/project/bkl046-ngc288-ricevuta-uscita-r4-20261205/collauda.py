from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

root=Path(__file__).parent
mod=runpy.run_path(str(root/"verifica.py"))
libs=mod["load"]()
fixture=root.parent/"BKL046-NGC288-ricevuta-console-R4-20261205/collauda.py"
if sha256(fixture.read_bytes()).hexdigest()!="9bb9c20165355e830c313327d2464133e7881395c4e8f0a7dde514619d6231d6":
    raise ValueError("Frozen preceding fixture differs")
output=Path(sys.argv[1])
argv=list(sys.argv)
with tempfile.TemporaryDirectory(prefix="NGC288-preclose-fixture-") as work:
    sys.argv=[str(fixture),str(Path(work)/"fixture.json")]
    try:
        seed=runpy.run_path(str(fixture))
    finally:
        sys.argv=argv

dq=seed["dq"]
raw=seed["console"](seed["obs"])
meta=seed["base"]|{"consoleSha256":sha256(raw).hexdigest()}
live=seed["scope"]["handle"]
close={key:seed["base"][key] for key in ("reservation","ticketSha256","pid","session","creationFiletime")}
close|={"schema":"BKL046_NGC288_WINDOW_CLOSE_RECEIPT_V1","action":"ORDINARY_WINDOW_CLOSE",
        "requestedFiletime":str(int(meta["observedFiletime"])+100)}
exited=live|{"state":"ORIGINAL_HANDLE_EXIT_OBSERVED","originalHandleExitCode":0,"popenExitAfter":0,
             "originalHandleExitFiletime":str(int(close["requestedFiletime"])+100)}
pre=dq["encode"](seed["positive"])
authority=seed["scope"]|{"console_raw":raw,"ticket_raw":seed["ticket_raw"],"ticket_pin":seed["pin"]}
args=authority|{"pre_raw":pre,"pre_pin":sha256(pre).hexdigest(),"exited":exited,"close_meta":close,"capture_meta":meta}

def after(**overrides):
    return mod["after_exit"](libs,**(args|overrides))

positive=after()
if not positive["witnessPassed"] or positive["nativeExecutionObserved"] or positive["authorizesScience"] or positive["authorizesRelease"]:
    raise ValueError("Final replica extent differs")
code_failure=after(exited=exited|{"originalHandleExitCode":4,"popenExitAfter":4})
if code_failure["witnessPassed"] or code_failure["originalHandleExitCode"]!=4:
    raise ValueError("Exit failure was not retained")
failed_raw=seed["console"](seed["refused"])
failed_pre=dq["encode"](seed["failure"])
read_failure=after(console_raw=failed_raw,capture_meta=meta|{"consoleSha256":sha256(failed_raw).hexdigest()},
                   pre_raw=failed_pre,pre_pin=sha256(failed_pre).hexdigest())
if read_failure["witnessPassed"] or read_failure["originalHandleExitCode"]!=0:
    raise ValueError("Read failure on normal exit was promoted")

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

rejected("changedBytes",lambda:after(pre_raw=pre+b" "),"NGC288_PRECLOSE_BYTES")
forged=dq["encode"](seed["positive"]|{"nativeObserved":True})
rejected("replicaPromoted",lambda:after(pre_raw=forged,pre_pin=sha256(forged).hexdigest()),"NGC288_PRECLOSE_SCOPE")
rejected("otherProcess",lambda:after(exited=exited|{"pid":800}),"NGC288_EXIT_PROCESS_IDENTITY")
rejected("reusedPid",lambda:after(exited=exited|{"creationFiletime":str(int(live["creationFiletime"])+1)}),"NGC288_EXIT_PROCESS_IDENTITY")
rejected("otherSession",lambda:after(exited=exited|{"session":8}),"NGC288_EXIT_PROCESS_IDENTITY")
rejected("handleNotObserved",lambda:after(exited=exited|{"state":"UNKNOWN"}),"UNTRUSTED_NATIVE_HANDLE")
rejected("differentCloseTicket",lambda:after(close_meta=close|{"ticketSha256":"0"*64}),"NGC288_CLOSE_RECEIPT_SCOPE")
rejected("forcedClose",lambda:after(close_meta=close|{"action":"TERMINATE"}),"NGC288_CLOSE_RECEIPT_SCOPE")
rejected("exitPredatesClose",lambda:after(exited=exited|{"originalHandleExitFiletime":meta["observedFiletime"]}),"NGC288_EXIT_TIMELINE")
rejected("noExitCode",lambda:after(exited=exited|{"popenExitAfter":None}),"NGC288_EXIT_CODE_UNOBSERVED")

report={"schema":"BKL046_NGC288_FITS_WITNESS_EXIT_OFFLINE_V1","cases":cases,
        "positiveReplicaSha256":sha256(dq["encode"](positive)).hexdigest(),
        "validReadFailureRetained":True,"validNonzeroExitRetained":True,
        "R4AdmissionRequested":False,"pixInsightExecuted":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
