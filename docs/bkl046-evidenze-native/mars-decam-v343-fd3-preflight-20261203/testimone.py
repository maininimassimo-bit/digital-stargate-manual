from hashlib import sha256
import json
from os import getpid,getppid
from pathlib import Path
import runpy
import sys

parent, pin, deployment, deployment_pin, report = sys.argv[1:]
if sha256(Path(parent).read_bytes()).hexdigest()!=pin:
    raise ValueError("PARENT_TEST_PIN")
entry=runpy.run_path(parent)
LiveProcess=entry["LiveProcess"]

class TestStopped(Exception):
    pass

class CaptureOnly:
    def run(self, **args):
        with LiveProcess(getpid()) as me, LiveProcess(getppid()) as node:
            child, operator=me.observe(),node.observe()
        assert args["scope"]["originalParentPid"]==child["pid"]
        assert args["scope"]["session"]==child["session"]==operator["session"]>0
        assert args["scope"]["originalParentFiletime"]==child["creationFiletime"]
        assert args["ack"]["callerPid"]==operator["pid"]
        for name,digest in (("descriptor",entry["DESCRIPTOR"]),("materials",entry["MATERIALS"]),("profile",entry["PROFILE"])):
            assert sha256(args[name]).hexdigest()==digest
        row={"parentPid":child["pid"],"operatorPid":operator["pid"],"session":child["session"],
             "creationFiletime":child["creationFiletime"],"reservation":args["scope"]["reservation"],
             "materialsVerified":True,"testStoppedBeforeLifecycle":True}
        with Path(report).open("x", encoding="utf-8",newline="\n") as f:
            json.dump(row,f,sort_keys=True)
        raise TestStopped

entry["run"].__globals__["GaiaQualification"]=CaptureOnly
try:
    entry["run"](Path(deployment),deployment_pin)
except TestStopped:
    pass
else:
    raise RuntimeError("NO_CAPTURE_BOUNDARY")
