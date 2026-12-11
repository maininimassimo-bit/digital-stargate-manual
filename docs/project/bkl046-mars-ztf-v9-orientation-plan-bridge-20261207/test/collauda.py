"""Exercise the staged plan signer with a local ephemeral key and actual DPAPI."""
from base64 import b64decode,b64encode
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from uuid import uuid4

HERE=Path(__file__).parent
LAUNCHER=HERE.parent/"launcher"
sys.path.insert(0,str(LAUNCHER))
from autorita_delegata import ControllerClaim,DelegatedAuthority
from conferma import OPERATION,wire
from consegna_piano import LEAF,publish_plan_envelope,read_delivered_plan
from emetti_piano import _bind_plan_vault,plan_binding
from firma_piano import bind_signed_plan
from orientation_layout import reviewed_probe_layout
from risolvi_piano import DESCRIPTOR
from vault_dpapi import NODE,primitives


def h(raw):
    return sha256(raw).hexdigest()


@contextmanager
def bridge(issuer=False):
    argv=[str(NODE),str(LAUNCHER/"ponte-stdio.cjs")]
    if issuer:
        argv.append("--issuer")
    p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        assert p.wait(timeout=5)==0 and not p.stderr.read()


def receiver():
    payload=json.loads(sys.stdin.buffer.readline())
    scope=payload.pop("admitted")
    options=dict(payload,authority=SimpleNamespace(read=lambda:scope))
    options["layout_raw"]=b64decode(options["layout_raw"],validate=True)
    try:
        binding,verify,cfg=read_delivered_plan(**options)
        assert verify(binding) and cfg["validatedLaunchBindingSha256"]==h(wire(binding))
        result=dict(verified=True,pin=h(wire(binding)),controlledProcess=True)
    except ValueError as exc:
        result=dict(verified=False,reason=str(exc),controlledProcess=True)
    print(json.dumps(result))


def scenario(root,mode):
    root.mkdir()
    reservation=str(uuid4())
    work=root/reservation
    claims=root/"claims"
    journal=root/"journal"
    for folder in (work,claims,journal):
        folder.mkdir()
    admitted=dict(operation=OPERATION,reservation=reservation,session=2,originalParentPid=100,
                   activeSha256="a"*64,originalSha256="b"*64)
    authority=SimpleNamespace(read=lambda:admitted)
    source=json.loads((HERE.parent/"riscontro-sonda.json").read_bytes())
    match=next(row for row in source["cases"] if row["case"]=="signed")
    report=match["derivedLayout"]
    assert report["replicaOnly"] and match["retainedSignatureVerified"] and match["releaseVerified"]
    raw_layout=b64decode(report["rawLayout"],validate=True)
    evidence={key:report[key] for key in ("policySha256","layoutSha256","reservation",
                                          "r4ReleaseSha256","operatorPermitSha256")}
    approved_layout,approved_evidence=evidence["layoutSha256"],h(wire(evidence))
    layout,confirmed=reviewed_probe_layout(lambda:(raw_layout,evidence),
        approved_layout_sha256=approved_layout,approved_evidence_sha256=approved_evidence)
    assert confirmed==evidence and evidence["reservation"]!=reservation
    assert json.loads(layout)["descriptorSha256"]==DESCRIPTOR
    def refuse(label,replacement,reason):
        try:
            reviewed_probe_layout(replacement,approved_layout_sha256=approved_layout,
                                  approved_evidence_sha256=approved_evidence)
        except ValueError as exc:
            assert str(exc)==reason,(label,str(exc))
        else:
            raise AssertionError(label)
    other=wire(dict(json.loads(layout),profileSlot=223))
    refuse("differentLayout",lambda:(other,evidence),"ZTF_SCIENCE_ORIENTATION_LAYOUT_APPROVAL")
    refuse("differentR4Receipt",lambda:(layout,dict(evidence,r4ReleaseSha256="0"*64)),
           "ZTF_SCIENCE_ORIENTATION_EVIDENCE_APPROVAL")
    args=dict(authority=authority,work=work,layout_raw=layout,layout_sha256=h(layout))
    binding=plan_binding(**args,request="testimone",nonce=uuid4().hex)
    if mode=="foreignLayout":
        binding["profileSlot"]=223
    fixture=json.loads(subprocess.run([str(NODE),str(HERE/"materiale-testimone.cjs")],
        input=wire(dict(directory=str(claims),start=dict(bindingSha256=h(wire(binding))))),
        capture_output=True,check=True,timeout=5).stdout)
    cfg=fixture["configuration"]
    public=json.loads(b64decode(cfg["trustRaw"],validate=True))["operator"]
    crypt,reality,_=primitives()
    token=reality()
    secret=bytearray(b64decode(fixture.pop("vaultKey"),validate=True))
    try:
        sealed=bytes(crypt(secret,True))
    finally:
        secret[:]=bytes(len(secret))
    reads=[]
    def verify_token():
        assert reality()==token
    def read_blob():
        reads.append(True)
        return sealed
    with bridge() as p:
        controller=ControllerClaim(p,cfg)
        claim=controller.acquire()
        assert controller.bind(authority.read,claim) and controller.shutdown()

    def vault():
        return _bind_plan_vault(**args,claim=claim,read_sealed=read_blob,blob_sha256=h(sealed),
            operator_public=public,journal=journal,verify_token=verify_token)
    def issue():
        with bridge(issuer=True) as p:
            emitter=DelegatedAuthority(p,cfg,read_live=authority.read,original_window=None,
                verify_exit=None,fetch_packet=None,invocation=None,plan_sign=vault())
            assert emitter.join_claim(reservation,claim)
            packet=emitter.issue_plan(binding)
            assert emitter.shutdown()
            return packet
    if mode=="ordinary":
        packet=issue()
        received,verify=bind_signed_plan(authority=authority,claim=claim,configuration=cfg,envelope=packet)
        assert received==binding and verify(binding)
        item=journal/(claim["sessionNonce"]+"-plan.json")
        persisted=item.read_bytes()
        assert persisted==wire(json.loads(packet)["body"])
        expected="ZTF_PLAN_EMIT_ALREADY_ISSUED"
        options=dict(**args,claim=claim,configuration=cfg,request=binding["request"],nonce=binding["nonce"])
        assert len(publish_plan_envelope(envelope=packet,**options))==64
        delivery=work/LEAF
        original=delivery.read_bytes()
        def receive_process(claim):
            payload=dict(options,authority=None,admitted=admitted,work=work.as_posix(),
                layout_raw=b64encode(layout).decode("ascii"),claim=claim)
            payload.pop("authority")
            result=subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__)),"receiver"],
                input=wire(payload)+b"\n",capture_output=True,check=True,timeout=10)
            assert not result.stderr
            return json.loads(result.stdout)
        recipients=[receive_process(claim),receive_process(claim)]
        assert all(row==dict(verified=True,pin=h(wire(binding)),controlledProcess=True) for row in recipients)
        refused=receive_process(dict(claim,claimSha256="0"*64))
        assert refused==dict(verified=False,reason="ZTF_BOUND_PLAN_CLAIM",controlledProcess=True)
        try:
            publish_plan_envelope(envelope=packet,**options)
        except ValueError as exc:
            assert str(exc)=="ZTF_PLAN_DELIVERY_EXISTS" and original==delivery.read_bytes()
        else:
            raise AssertionError("Signed delivery was overwritten")
        _,prepared_guard,_=read_delivered_plan(**options)
        tampered=json.loads(original)
        tampered["bindingSha256"]="0"*64
        delivery.write_bytes(wire(tampered))
        assert not prepared_guard(binding)
        refused=receive_process(claim)
        assert refused==dict(verified=False,reason="ZTF_PLAN_DELIVERY_FRAME",controlledProcess=True)
    else:
        expected="ZTF_PLAN_EMIT_EXACT_BINDING"
    try:
        issue()
    except ValueError as exc:
        assert str(exc)==expected,(str(exc),expected)
    else:
        raise AssertionError(expected)
    if mode=="ordinary":
        assert item.read_bytes()==persisted
    else:
        assert not list(journal.iterdir())
    assert len(reads)==int(mode=="ordinary")
    return dict(case=mode,independentReason=expected,vaultReads=len(reads),reservation=reservation,
        exactPlanReadback=mode=="ordinary",verifiedConsumers=len(recipients) if mode=="ordinary" else 0,intentFiles=len(list(journal.iterdir())),
        probeLayoutSha256=approved_layout,probeEvidenceSha256=approved_evidence,nativeProductionTrust=False)


if len(sys.argv)>1:
    receiver()
else:
    with tempfile.TemporaryDirectory(prefix="plan-delivery-",dir=HERE) as name:
        cases=[scenario(Path(name)/mode,mode) for mode in ("ordinary","foreignLayout")]
    print(json.dumps(dict(cases=cases,fixtureEd25519=True,actualDpapi=True,canonicalRegistryWritten=False,
        productionServiceStarted=False,pixInsightStarted=False,nativeAdmission=False,
        replacedDeliveryRejected=True,wrongEnrollmentRejected=True,overwriteRefused=True,
        alteredProbeLayoutAndProvenanceRejected=True)))
