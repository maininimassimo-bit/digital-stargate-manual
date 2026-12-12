from hashlib import sha256
import json
from pathlib import Path
from socket import gethostname
import subprocess
import sys
from threading import Event

import host_servizio as host
import service_scm as scm

here=Path(__file__).parent
records=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=records.read_bytes()
def rejected(thunk,reason):
    try:
        thunk()
    except ValueError as exc:
        assert str(exc)==reason,exc
    else:
        raise AssertionError(reason)

configured="S-1-5-80-1234-2345-3456-4567-5678"
host.assert_identity(configured,sid=configured,session=0,host="DSG-SHARED")
rejected(lambda:host.assert_identity(configured,sid=configured,session=2,host="DSG-SHARED"),"PJSR_SERVICE_TOKEN")
rejected(lambda:host.assert_identity(configured,sid=configured,session=0,host="OTHER-HOST"),"PJSR_SERVICE_TOKEN")
rejected(lambda:host.assert_identity(configured,sid=configured+"2",session=0,host="DSG-SHARED"),"PJSR_SERVICE_TOKEN")
rejected(lambda:host.assert_identity("S-1-5-18",sid="S-1-5-18",session=0,host="DSG-SHARED"),"PJSR_SERVICE_TOKEN")
rejected(lambda:host.verify_runtime({"python":sys.executable}),"PJSR_SERVICE_RUNTIME_LOCATION")
assert gethostname().upper()=="DSG-SHARED" and host.windows_session()>0
observed=subprocess.run([sys.executable,"-I","-S","-B",str(here/"host_servizio.py"),"a"*64],
                       capture_output=True,text=True,timeout=5)
assert observed.returncode==13 and observed.stdout=="" and observed.stderr.strip()=="PJSR_SERVICE_TOKEN"

# Direct Windows API invocation from this interactive context must also refuse.
def forbidden():
    raise AssertionError("SCM launched workload from interactive console")
try:
    scm.dispatch(forbidden)
except OSError as exc:
    assert exc.winerror==1063,exc  # ERROR_FAILED_SERVICE_CONTROLLER_CONNECT
else:
    raise AssertionError("SCM invocation unexpectedly succeeded")

status=[]
def report(state,controls,error,checkpoint,hint):
    status.append((state,controls,error,checkpoint,hint))
def normal(stop):
    stop.set()
assert scm.lifecycle(report,Event(),lambda:normal)==0
assert status==[(2,0,0,1,15000),(4,1,0,0,0),(1,0,0,0,0)]

status.clear()
assert scm.lifecycle(report,Event(),lambda:None)==1066
assert status==[(2,0,0,1,15000),(1,0,1066,0,0)]
status.clear()
assert scm.lifecycle(report,Event(),lambda:(lambda _:None))==1066
assert status==[(2,0,0,1,15000),(4,1,0,0,0),(1,0,1066,0,0)]
assert records.read_bytes()==before

row=dict(schema="BKL046_MARS_PJSR_WINDOWS_SERVICE_BOUNDARY_FIXTURE_V1",
         actualScmRejectedInteractiveCall=True,interactiveEntryDeniedBeforeConfig=True,
         protectedRuntimeScopeChecked=True,serviceIdentityPolicyFixturePassed=True,
         serviceLifecycleSimulated=True,installedServiceQualified=False,
         canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(row,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
