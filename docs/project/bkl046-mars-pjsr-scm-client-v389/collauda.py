import json
from pathlib import Path
import runpy
import sys
from uuid import uuid4

here=Path(__file__).parent
api=runpy.run_path(str(here/"osserva-servizio.py"))
eventlog=api["service_status"]("EventLog")
assert eventlog["state"]==4 and eventlog["pid"]>0
unknown="DSG-absent-fixture-"+uuid4().hex
assert api["service_status"](unknown) is None
assert api["service_status"](api["SERVICE"]) is None

def rejected(call,reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc)==reason,str(exc)
    else:
        raise AssertionError(reason)

rejected(lambda:api["observe"]("b"*64),"PJSR_BROKER_SCM_ABSENT")
stopped=dict(pid=0,state=1,serviceType=16,winError=0,serviceError=0)
rejected(lambda:api["validate_status"](stopped),"PJSR_BROKER_SCM_NOT_RUNNING")
valid=dict(pid=100,state=4,serviceType=16,winError=0,serviceError=0)
assert api["validate_status"](valid)==100
facts=dict(pid=100,session=0,exe=str(api["IMAGE"]))
api["validate_identity"](facts,api["SID"])
for changes,sid in (({"session":2},api["SID"]),({"exe":sys.executable},api["SID"]),(dict(),"S-1-5-18")):
    rejected(lambda:api["validate_identity"]({**facts,**changes},sid),"PJSR_BROKER_SCM_PROCESS_IDENTITY")
result=dict(actualScmLookup=True,knownServiceRunning=True,productionServiceAbsent=True,
            stoppedRejected=True,wrongSidOrImageOrSessionRejected=True,
            productionTokenVerified=False,startedService=False)
with Path(sys.argv[1]).open("x",encoding="utf-8") as file:
    json.dump(result,file,sort_keys=True)
print(json.dumps(result,sort_keys=True))