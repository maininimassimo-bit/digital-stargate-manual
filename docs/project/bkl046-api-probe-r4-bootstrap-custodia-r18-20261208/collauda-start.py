"""Verify the candidate session preserves the original process before checking custody."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import types

ROOT=Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/"
          "vm-dsg-shared-candidata-python-custodia-r18-20261208")
OPERATION="fc12570cd8699e707a83ef12629399c3"
DIGEST="487681b0ea9e84aa4cb6ba0ad51338141cb2e3fa4068cf3e267fc9b1e32c717f"


def require(condition,reason):
    if not condition:
        raise AssertionError(reason)


def load():
    raw=(ROOT/f"candidate-descriptor-{OPERATION}.json").read_bytes()
    require(sha256(raw).hexdigest()==DIGEST,"Descriptor pin")
    descriptor=json.loads(raw)
    path=ROOT/"project/tools/scientific_transients/probe_session.py"
    pin=next(r for r in descriptor["rows"] if r["path"]==path.as_posix())
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin["sha256"] and len(data)==pin["byteLength"],"Session pin")
    module=types.ModuleType("probe_session")
    exec(compile(data,str(path),"exec"),module.__dict__)
    return module, descriptor["scope"]


class HeldWitness:
    def __init__(self, process):
        self.process=process

    def capture(self):
        return {"witness":True}


def exercise(module, scope, loss_stage):
    event_order=[]
    fake=object()
    error=RuntimeError("FIXTURE_CUSTODIAN_EXITED")

    def verify_scope(stage, seen):
        require(seen==scope,"Original binding")
        event_order.append(stage)

    def verify_source_locks():
        event_order.append("source-locks")

    def emit(name,details):
        event_order.append(name)
        return {"fixture":True}

    def spawn(*args):
        require(args==("witness","entry","scratch"),"Original variables")
        event_order.append("spawn-boundary")
        if loss_stage=="before-spawn":
            raise error
        return fake

    def verify_after_capture(process):
        require(process is fake and session.process is fake and session.held.process is fake
                and session.native_identity=={"witness":True},"Original process was not retained before liveness check")
        event_order.append("after-capture")
        if loss_stage=="after-capture":
            raise error

    def no_call(*args):
        raise AssertionError("Unexpected provider")

    session=module.ApiProbeSession(scope,budget=types.SimpleNamespace(require_running=lambda:None,check=lambda:None),
                                  providers={**{name:no_call for name in module.PROVIDER_NAMES},
                                  "verify_scope":verify_scope,"write_event":emit},
                                  components={"spawn_native":spawn,"verify_after_capture":verify_after_capture,
                                              "HeldNativeProcess":HeldWitness,"NativeReadLocks":no_call})
    session.state="PREPARED"
    session.source_locks=types.SimpleNamespace(verify=verify_source_locks)
    session.preparation={"executable":"witness","entry":"entry","work":"scratch","entryPin":{"fixture":True}}
    if loss_stage=="none":
        require(session.start_once()["state"]=="RUNNING","Healthy state")
        require(event_order[-3:]==["spawn-boundary","after-capture","AFTER_ORIGINAL_NATIVE_CAPTURE"],"Healthy ordering")
    else:
        try:
            session.start_once()
        except RuntimeError as err:
            require(err is error,"Wrong failure")
        else:
            raise AssertionError("Loss accepted")
        require(session.state=="HOLD" and session.first_error is error and session.start_attempted,"Original failure")
        require((session.process is fake)==(loss_stage=="after-capture"),"Unexpected retained process")
        try:
            session.start_once()
        except ValueError as err:
            require(str(err)=="API_PROBE_FAILED_NO_RETRY","Unexpected extra action")
        else:
            raise AssertionError("Second start allowed")
        require(event_order.count("spawn-boundary")==1 and session.first_error is error,"A retry changed state")
    return {"scenario":loss_stage,"state":session.state,"processRetained":session.process is fake}


def main():
    module,scope=load()
    result=[exercise(module,scope,stage) for stage in ("none","before-spawn","after-capture")]
    print(json.dumps({"schema":"BKL046_API_PROBE_R4_R18_START_RETENTION_TEST_V1","results":result,
                      "nativeAdmissionRequested":False,"pixInsightStarted":False,"canonicalRegistryAccesses":0},
                      sort_keys=True,indent=2))


if __name__=="__main__":
    main()
