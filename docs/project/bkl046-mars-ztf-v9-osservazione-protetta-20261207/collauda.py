"""Exercise the independently signed observation with DPAPI and actual Node."""
from base64 import b64decode,b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import time_ns
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from conferma import OPERATION,wire
from osservazione import bind_observation
from vault_dpapi import NODE,NODE_PIN,_bind_vault,primitives

scope=dict(operation=OPERATION,reservation=str(uuid4()),session=2,sessionNonce=uuid4().hex,
    operatorGrantSha256="a"*64,activeSha256="b"*64,originalSha256="c"*64,originalParentPid=100)
now=time_ns()//1000000
permit=wire(dict(schema="ZTF_SCIENCE_ACTION_PERMIT_V1",action="START_NATIVE",operation=OPERATION,
    reservation=scope["reservation"],session=2,sessionNonce=scope["sessionNonce"],slot=1,profileSlot=221,
    bindingSha256="d"*64,operatorGrantSha256=scope["operatorGrantSha256"],notBeforeMs=now,expiresAtMs=now+10000,
    entrySha256="e"*64,argvSha256="f"*64,startupScriptSha256="e"*64))
result=subprocess.run([str(NODE),str(HERE/"materiale-testimone.cjs")],
    input=wire(dict(scope=scope,pendingPermit=b64encode(permit).decode("ascii"))),
    capture_output=True,check=True,timeout=4)
data=json.loads(result.stdout)
del result
source=dict(scope)
crypt,reality,_=primitives()
ephemeral=bytearray(b64decode(data.pop("fixtureSecret"),validate=True))
try:
    sealed=bytes(crypt(ephemeral,True))
finally:
    ephemeral[:]=bytes(len(ephemeral))


def bind(name,**changes):
    options=dict(scope=scope,observer_public=data["observerPublic"],observer_sha256=data["observerSha256"],
        operator_public=data["operatorPublic"],read_live=lambda:dict(source),
        read_packet=lambda:b64decode(data[name],validate=True),expected_action="START_NATIVE")
    return bind_observation(**{**options,**changes})


def expect(callback,reason):
    try:
        callback()
    except ValueError as exc:
        assert str(exc)==reason,(exc,reason)
    else:
        raise AssertionError(reason)


reader=bind("correct")
assert reader()==permit
for key,reason in [("expired","ZTF_OBSERVER_TIME"),("foreign","ZTF_OBSERVER_SCOPE"),
                   ("wrongSignature","ZTF_OBSERVER_SIGNATURE"),("wrongBody","ZTF_OBSERVER_PERMIT")]:
    expect(bind(key),reason)
expect(bind("correct",operator_public=data["observerPublic"]),"ZTF_OBSERVER_KEY_PIN")
source["activeSha256"]="0"*64
expect(reader,"ZTF_OBSERVER_R4_DRIFT")
source.update(scope)
token=reality()

def verify_fixture_token():
    assert reality()==token


sign=_bind_vault(node=NODE,node_sha256=NODE_PIN,blob_sha256=sha256(sealed).hexdigest(),
    operator_public=data["operatorPublic"],read_sealed=lambda:sealed,read_authorized=reader,
    verify_token=verify_fixture_token)
signature=sign(permit)
verify="""
const c=require("node:crypto"),fs=require("node:fs");
const r=JSON.parse(fs.readFileSync(0,"utf8"));
const key=c.createPublicKey({key:Buffer.from(r.key,"base64"),type:"spki",format:"der"});
if(!c.verify(null,Buffer.from(r.body,"base64"),key,Buffer.from(r.sig,"base64")))process.exit(2);
"""
result=subprocess.run([str(NODE),"-e",verify],input=wire(dict(key=data["operatorPublic"],
    body=b64encode(permit).decode("ascii"),sig=b64encode(signature).decode("ascii"))),
    capture_output=True,check=True,timeout=4)
assert not result.stderr
print(json.dumps(dict(observedPermitVerified=True,dpapiSignatureVerified=True,negativeControls=6,
    forgedObserverRefused=True,expiredObservationRefused=True,foreignReservationRefused=True,
    coordinatorDriftRefused=True,productionServiceStarted=False,pixInsightStarted=False,
    productionAuthorityEstablished=False)))
