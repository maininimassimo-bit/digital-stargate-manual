"""Validate real capacity counters and both fail-closed dispatch points."""
from contextlib import nullcontext
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE/"launcher"))
from capacita_avvio import enforce_capacity,inspect_capacity
from controllore_r4 import R4,run_bound_attempt
from tentativo import execute_admitted_parent


def require_error(expected,callback):
    try:
        callback()
    except ValueError as exc:
        assert str(exc)==expected,(str(exc),expected)
    else:
        raise AssertionError(expected)


sample=inspect_capacity(HERE,R4/"state")
assert sample["available"]["physicalBytes"]>0 and sample["available"]["commitBytes"]>0
assert sample["minimum"]["outputBytes"]>640*1024**2
assert sample["minimum"]["registryBytes"]>=32768
measured_pass=all(sample["available"][name]>=limit for name,limit in sample["minimum"].items())
boundary=dict(sample,available=dict(sample["minimum"]))
assert enforce_capacity(boundary) is True
failures=[]
for name,limit in boundary["minimum"].items():
    poor=deepcopy(boundary)
    poor["available"][name]=limit-1
    code="ZTF_CAPACITY_"+name.upper()
    require_error(code,lambda:enforce_capacity(poor))
    failures.append(code)


def forbidden(*args,**kwargs):
    raise AssertionError("Unexpected action")


poor=deepcopy(boundary)
poor["available"]["registryBytes"]=0
require_error("ZTF_CAPACITY_REGISTRYBYTES",lambda:run_bound_attempt(guardian_argv=[],parent_argv=[],
    state=R4/"state",work_base=HERE,authorize_acquire=forbidden,bind_acquired_claim=forbidden,
    preflight=lambda:enforce_capacity(poor),seconds=3))

for late in (False,True):
    seen=[]
    def can_start():
        seen.append("capacity")
        if late and len(seen)==1:
            return True
        return False

    def request_permit(candidate):
        seen.append("permit")
        return {"fixture":True}

    def start_callback(*,authorize,consume):
        request={"fixture":True}
        permission=authorize(request)
        consume(permission,request)
        forbidden()

    lab=SimpleNamespace(native_launch=SimpleNamespace(read_prepared_start=forbidden),
        prepare_native=lambda *_:nullcontext(),start_native=start_callback)
    gate=SimpleNamespace(bind_prepared_start=lambda _:True,authorize_start=request_permit,
        consume_start=forbidden)
    require_error("ZTF_CAPACITY_PRELAUNCH",lambda:execute_admitted_parent(lab,None,gate,node=None,
        title="fixture",window_class="fixture",seconds=3,check_capacity=can_start))
    assert seen==(["capacity","permit","capacity"] if late else ["capacity"]),seen

print(json.dumps(dict(**sample,measuredPreflightPass=measured_pass,boundariesRefused=failures,
    registryShortageBeforeAcquire=True,shortageBeforePermit=True,shortageBeforePermitConsumption=True,
    processStarted=False,pixInsightStarted=False,nativeAdmission=False)))
