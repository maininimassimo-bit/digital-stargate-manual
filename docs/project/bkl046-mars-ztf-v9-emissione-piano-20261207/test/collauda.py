"""Exercise the staged plan signer with a local ephemeral key and actual DPAPI."""
from base64 import b64decode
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
from emetti_piano import _bind_plan_vault,plan_binding
from firma_piano import bind_signed_plan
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
    orientations={name:dict(transform="flipY",pixelCenterOffset=0.5,maxArcsec=0.01) for name in ("Orion","M20")}
    layout=wire(dict(schema="BKL046_ZTF_NATIVE_REVIEWED_LAYOUT_V1",descriptorSha256=DESCRIPTOR,
        profileSlot=221,orientation=orientations))
    args=dict(authority=authority,work=work,layout_raw=layout,layout_sha256=h(layout))
    binding=plan_binding(**args,request="testimone",nonce=uuid4().hex)
    if mode=="foreignLayout":
        binding["profileSlot"]=222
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
        exactPlanReadback=mode=="ordinary",intentFiles=len(list(journal.iterdir())))


with tempfile.TemporaryDirectory(prefix="plan-issuer-",dir=HERE) as name:
    cases=[scenario(Path(name)/mode,mode) for mode in ("ordinary","foreignLayout")]
print(json.dumps(dict(cases=cases,fixtureEd25519=True,actualDpapi=True,canonicalRegistryWritten=False,
    productionServiceStarted=False,pixInsightStarted=False,nativeAdmission=False)))
