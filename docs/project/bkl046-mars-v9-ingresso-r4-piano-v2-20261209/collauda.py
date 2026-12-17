"""Move a reviewed V2 fixture through run_role, launcher and controller."""
from base64 import b64encode
from contextlib import contextmanager
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace


root=Path(__file__).parent.resolve()
stage=root/"replica-v2"
composed=Path(sys.argv[1]).resolve(strict=True)
proposal=(composed/"proposal.json").read_bytes()
proposal_pin=sha256(proposal).hexdigest()
manifest_pin=sha256((stage/"manifest-scm.json").read_bytes()).hexdigest()
loader=runpy.run_path(str(stage/"carica_scm.py"))
with loader["open_package"](stage,manifest_pin,expose_guard=True) as (count,verify):
    import ingresso_interattivo as entry
    import launcher_orientamento as launch
    import controller_dispatch as controller
    from conferma import wire
    assert count==59 and verify()
    controller.R4=composed
    calls=[]
    verifies=[]
    starts=[]

    class Actor:
        def preflight(self): return True

    @contextmanager
    def held(**kwargs):
        assert kwargs["manifest_sha256"]==manifest_pin and verify()
        yield Actor(),configuration

    @contextmanager
    def worker(argv):
        asserts=["observer"]
        assert argv==asserts
        yield SimpleNamespace(wait=lambda timeout:0,stderr=io.BytesIO())

    def run_witness(**kwargs):
        assert kwargs["require_permit"] and callable(kwargs["process_custody"])
        assert kwargs["preflight"]() is True
        calls.append(kwargs["guardian_argv"])
        return dict(fixture=True)

    def verify_configuration(*args):
        verifies.append(True)
        return True

    stage_logon="S-1-5-5-7-8"
    signed_inputs=dict(launcherSha256=manifest_pin)
    trust="1"*64
    observer=b"observer-fixture"
    trust_doc=wire(dict(operator=b64encode(b"operator-fixture").decode()))
    configuration=dict(trustSha256=trust,installed=signed_inputs,
                       trustRaw=b64encode(trust_doc).decode(),claimDirectory="unused-in-fixture",
                       claimIdentity={},subjectSha256="2"*64)
    configuration.update({name:b64encode(b"offline receipts").decode() for name in entry.PACKETS
                          if name not in configuration})
    plan=dict(schema="ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",profileDirectory=str(root),
              profileSlot="fixture",title="Fixture",windowClass=None,maxArcsec=.05,seconds=5,
              observerBlob="fixture",observerBlobSha256="3"*64,
              r4Proposal=b64encode(proposal).decode(),r4ProposalSha256=proposal_pin)

    def arguments(record, bind_to=None):
        raw=wire(record)
        service=dict(interactivePlanSha256=sha256(raw if bind_to is None else bind_to).hexdigest(),
                     configuration=configuration,interactiveLauncherSha256="4"*64,
                     workBase="O:/dsg-shared-runtime-v3",logonSid=stage_logon,
                     observerPublic=b64encode(observer).decode(),observerSha256=sha256(observer).hexdigest(),
                     bridgeSha256=sha256((stage/"probe/ponte-sonda.cjs").read_bytes()).hexdigest(),seconds=5)
        entry.parse_service_plan=lambda _:service
        service_raw=wire(dict(fixture=True))
        return dict(package=stage,manifest_pin=manifest_pin,launcher_pin="4"*64,
                    service_plan=service_raw,service_plan_pin=sha256(service_raw).hexdigest(),
                    interactive_plan=raw,trust_pin=trust,image_pin="5"*64,
                    self_command=lambda role:[role],verify_custody=verify)

    entry.local_facts=lambda:dict(session=1)
    entry._ordinary_logon=lambda:stage_logon
    entry.slot_leaves=lambda slot:None
    entry.open_record=lambda path:io.BytesIO(b"node-fixture")
    entry.NODE_PIN=sha256(b"node-fixture").hexdigest()
    entry.verify_signed_configuration=verify_configuration
    entry.verify_service_can_start=lambda image:starts.append(image) is None
    entry.require_capacity=lambda work,r4:True
    entry.worker=worker
    entry.observe_spawn=lambda process:SimpleNamespace(close=lambda:None)
    entry.ObserverControl=lambda *args:SimpleNamespace(configure=lambda *args:True)
    entry.identity=lambda *args,**kwargs:"fixture-identity"
    launch.hold_controller=held
    controller._run=run_witness

    status=entry.run_role("verify",**arguments(plan))
    assert status==dict(authorityVerified=True,capacityVerified=True,admissionRequested=False)
    assert not calls and not starts
    result=entry.run_role("controller",**arguments(plan))
    assert result==dict(fixture=True) and len(calls)==1 and len(starts)==2
    assert calls[0][-2:]==["--registry-current-sha256",json.loads(proposal)["currentSha256"]]
    assert len(verifies)==2

    def reject(record,reason,bind_to=None):
        try:
            entry.run_role("controller",**arguments(record,bind_to))
        except ValueError as exc:
            assert reason in str(exc),str(exc)
        else:
            raise AssertionError(reason)
        assert len(calls)==1 and len(starts)==2 and len(verifies)==2

    reject(dict(plan,r4ProposalSha256="0"*64),"ZTF_INTERACTIVE_R4_PROPOSAL")
    reject(dict(plan,schema="ZTF_ORIENTATION_INTERACTIVE_PLAN_V1"),"ZTF_INTERACTIVE_PLAN_FORMAT")
    reject(dict(plan,title="altered"),"ZTF_INTERACTIVE_PLAN_PIN",wire(plan))
    print(json.dumps(dict(packageMembers=count,verifiedRoleReached=True,controllerRoleReached=True,
        historicalPlanRejected=True,anticipatedPlanHashEnforced=True,proposalHashEnforced=True,
        actualServiceStarted=False,pixInsightStarted=False,admissionRequested=False),sort_keys=True))
