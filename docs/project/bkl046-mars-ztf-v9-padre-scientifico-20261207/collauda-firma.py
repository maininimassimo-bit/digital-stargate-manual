"""Exercise the actual plan signature and reject changes before input custody."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent/"launcher"))
from conferma import OPERATION,wire
from firma_piano import bind_signed_plan
from vault_dpapi import NODE

JS="""
const fs=require("node:fs"),crypto=require("node:crypto");
const row=JSON.parse(fs.readFileSync(0,"utf8"));
const canon=value=>value===null||typeof value!=="object"?value:Array.isArray(value)?value.map(canon):
    Object.fromEntries(Object.keys(value).sort().map(key=>[key,canon(value[key])]));
const encode=value=>Buffer.from(JSON.stringify(canon(value)),"utf8");
const h=value=>crypto.createHash("sha256").update(value).digest("hex");
const keys=Object.fromEntries(["arb","rq","deployment","operator"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const trust=encode({schema:"ZTF_SCIENCE_ROLE_TRUST_V1",...Object.fromEntries(Object.entries(keys).map(([role,pair])=>
    [role,pair.publicKey.export({format:"der",type:"spki"}).toString("base64")]))});
const body={schema:"BKL046_ZTF_SIGNED_R4_PLAN_V1",sessionNonce:row.claim.sessionNonce,claimSha256:row.claim.claimSha256,
    binding:row.binding};
function packet(role){
    return encode({body,signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")}).toString("base64");
}
console.log(JSON.stringify({configuration:{trustRaw:trust.toString("base64"),trustSha256:h(trust),
    validatedLaunchBindingSha256:h(encode(row.binding))},valid:packet("operator"),wrongRole:packet("deployment")}));
"""

scope=dict(operation=OPERATION,reservation=str(uuid4()),session=2,originalParentPid=100,
           activeSha256="a"*64,originalSha256="b"*64)
claim=dict(action="ACQUIRE",claimSha256="c"*64,sessionNonce=uuid4().hex)
binding=dict(scope,workRoot="O:/fixture/"+scope["reservation"],profileSlot=221,request="testimone",
             orientation={"Orion":{"pixelCenterOffset":0.5,"maxArcsec":0.01}})
fixture=json.loads(subprocess.run([str(NODE),"-e",JS],input=wire(dict(claim=claim,binding=binding)),
    capture_output=True,check=True,timeout=5).stdout)
authority=SimpleNamespace(read=lambda:scope)
configuration=fixture["configuration"]
raw=b64decode(fixture["valid"],validate=True)
actual,verify=bind_signed_plan(authority=authority,claim=claim,configuration=configuration,envelope=raw)
assert actual==binding and verify(binding) is True and verify(dict(binding,profileSlot=222)) is False
altered=dict(scope,originalParentPid=101)
cases=(
    (dict(authority=SimpleNamespace(read=lambda:altered)),"ZTF_BOUND_PLAN_SCOPE"),
    (dict(claim=dict(claim,claimSha256="e"*64)),"ZTF_BOUND_PLAN_CLAIM"),
    (dict(envelope=b64decode(fixture["wrongRole"],validate=True)),"ZTF_BOUND_PLAN_SIGNATURE"),
    (dict(configuration=dict(configuration,trustSha256="0"*64)),"ZTF_BOUND_PLAN_TRUST_PIN"),
    (dict(configuration=dict(configuration,validatedLaunchBindingSha256="d"*64)),"ZTF_BOUND_PLAN_SCOPE"),
)
for overrides,reason in cases:
    args=dict(authority=authority,claim=claim,configuration=configuration,envelope=raw)
    args.update(overrides)
    try:
        bind_signed_plan(**args)
    except ValueError as exc:
        assert str(exc)==reason,(str(exc),reason)
    else:
        raise AssertionError(reason)
print(json.dumps(dict(bindingSha256=sha256(wire(actual)).hexdigest(),sealedPlanVerified=True,
    changedAfterVerifyRefused=True,negativeControls=[reason for _,reason in cases],fixtureEd25519=True,
    nativeAdmission=False,pixInsightStarted=False)))
