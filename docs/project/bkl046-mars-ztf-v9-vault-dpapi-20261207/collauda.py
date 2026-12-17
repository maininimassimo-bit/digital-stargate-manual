"""Exercise the vault cryptography using an ephemeral key under the current user."""
from base64 import b64encode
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
from vault_dpapi import NODE,NODE_PIN,_bind_vault,bind_service_vault,primitives

crypt,reality,_=primitives()
generator="""
const c=require("node:crypto");
const {privateKey,publicKey}=c.generateKeyPairSync("ed25519");
const key=privateKey.export({format:"der",type:"pkcs8"});
try{process.stdout.write(publicKey.export({format:"der",type:"spki"}).toString("base64")+"\\n");
    process.stdout.write(key);}finally{key.fill(0);}
"""
public,raw=subprocess.run([str(NODE),"-e",generator],capture_output=True,check=True,timeout=4).stdout.split(b"\n",1)
operator=public.decode("ascii")
key=bytearray(raw)
del raw
try:
    sealed=bytes(crypt(key,True))
finally:
    key[:]=bytes(len(key))
blob_pin=sha256(sealed).hexdigest()
base=dict(schema="ZTF_SCIENCE_ACTION_PERMIT_V1",operation=OPERATION,reservation=str(uuid4()),session=2,slot=1,
    bindingSha256="a"*64,sessionNonce=uuid4().hex,operatorGrantSha256="b"*64)
now=time_ns()//1000000
start=wire(dict(base,action="START_NATIVE",entrySha256="c"*64,profileSlot=221,
    startupScriptSha256="d"*64,argvSha256="e"*64,notBeforeMs=now,expiresAtMs=now+10000))
close=wire(dict(base,action="CLOSE_NATURAL",request="fixture",nonce=uuid4().hex,
    descriptorSha256="f"*64,terminalSha256="c"*64,frameSha256="d"*64,pid=123,hwnd=456,
    creationFiletime="134400000000000000",notBeforeMs=now,expiresAtMs=now+10000))
verifier="""
const c=require("node:crypto"),fs=require("node:fs");
const r=JSON.parse(fs.readFileSync(0,"utf8"));
const key=c.createPublicKey({key:Buffer.from(r.public,"base64"),format:"der",type:"spki"});
if(!c.verify(null,Buffer.from(r.raw,"base64"),key,Buffer.from(r.signature,"base64")))process.exit(2);
"""


def sign_and_verify(sign,raw):
    signature=sign(raw)
    result=subprocess.run([str(NODE),"-e",verifier],input=wire(dict(public=operator,
        raw=b64encode(raw).decode("ascii"),signature=b64encode(signature).decode("ascii"))),
        capture_output=True,timeout=4)
    assert result.returncode==0 and not result.stderr


def reject(action,expected):
    try:
        action()
    except ValueError as exc:
        assert str(exc)==expected,(exc,expected)
    else:
        raise AssertionError(expected)


state={"body":start,"reads":0}
observed_token=reality()

def verify_fixture_token():
    assert reality()==observed_token


def read_blob():
    state["reads"]+=1
    return sealed


def bind(**overrides):
    options=dict(node=NODE,node_sha256=NODE_PIN,read_sealed=read_blob,blob_sha256=blob_pin,
        operator_public=operator,read_authorized=lambda:state["body"],verify_token=verify_fixture_token)
    return _bind_vault(**{**options,**overrides})


sign=bind()
sign_and_verify(sign,start)
state["body"]=close
sign_and_verify(sign,close)
reject(lambda:sign(close),"ZTF_VAULT_ORDER")
before=state["reads"]
reject(lambda:bind()(start),"ZTF_VAULT_OBSERVATION")
assert before==state["reads"]
state["body"]=start
reject(lambda:bind(blob_sha256="0"*64)(start),"ZTF_VAULT_BLOB_PIN")
reject(lambda:bind(operator_public="wrong")(start),"ZTF_VAULT_OPERATOR_KEY")

seen=iter((start,close))
reject(lambda:bind(read_authorized=lambda:next(seen))(start),"ZTF_VAULT_OBSERVATION_DRIFT")
before=state["reads"]
reject(lambda:bind_service_vault(read_sealed=read_blob,blob_sha256=blob_pin,operator_public=operator,
    read_authorized=lambda:start),"ZTF_VAULT_RESTRICTED_SESSION")
assert before==state["reads"]
print(json.dumps(dict(dpapiCurrentUser=True,ephemeralKey=True,signedActionsVerified=2,replayRefused=True,
    wrongBodyBeforeReadRefused=True,blobPinRefused=True,wrongKeyRefused=True,observationDriftRefused=True,
    ordinaryTokenRefusedByProductionEntry=True,restrictedServiceQualified=False,
    productionBlobAccessed=False,productionServiceStarted=False,pixInsightStarted=False)))
