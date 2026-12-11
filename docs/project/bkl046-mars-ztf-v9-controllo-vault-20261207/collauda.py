"""Exercise the vault transaction with a separate real observer process and DPAPI."""
from base64 import b64encode,b64decode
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
from transazione_vault import _bind_transaction
from vault_dpapi import NODE,NODE_PIN,_bind_vault,primitives

crypt,reality,_=primitives()
token=reality()
scope=dict(operation=OPERATION,reservation=str(uuid4()),session=2,sessionNonce=uuid4().hex,
    operatorGrantSha256="a"*64,activeSha256="b"*64,originalSha256="c"*64,originalParentPid=100)
base={key:scope[key] for key in ("operation","reservation","session","sessionNonce","operatorGrantSha256")}
base.update(schema="ZTF_SCIENCE_ACTION_PERMIT_V1",slot=1,bindingSha256="d"*64)
now=time_ns()//1000000
start=wire(dict(base,action="START_NATIVE",profileSlot=221,entrySha256="e"*64,argvSha256="f"*64,
    startupScriptSha256="e"*64,notBeforeMs=now,expiresAtMs=now+10000))
close=wire(dict(base,action="CLOSE_NATURAL",request="fixture",nonce=uuid4().hex,pid=101,hwnd=110,
    creationFiletime="134400000000000000",descriptorSha256="1"*64,terminalSha256="2"*64,
    frameSha256="3"*64,notBeforeMs=now,expiresAtMs=now+10000))
verify="""
const c=require("node:crypto"),fs=require("node:fs");
const row=JSON.parse(fs.readFileSync(0,"utf8"));
const key=c.createPublicKey({key:Buffer.from(row.key,"base64"),format:"der",type:"spki"});
if(!c.verify(null,Buffer.from(row.text,"base64"),key,Buffer.from(row.signature,"base64")))process.exit(2);
"""


def signcheck(raw,signature,key):
    assert subprocess.run([str(NODE),"-e",verify],input=wire(dict(text=b64encode(raw).decode("ascii"),
        signature=b64encode(signature).decode("ascii"),key=key)),capture_output=True,timeout=4).returncode==0


def refuse(callback,reason):
    try:
        callback()
    except ValueError as exc:
        assert str(exc)==reason,(exc,reason)
    else:
        raise AssertionError(reason)


with subprocess.Popen([str(NODE),str(HERE/"osservatore-testimone.cjs")],
                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as observer:
    material=json.loads(observer.stdout.readline())
    ephemeral=bytearray(b64decode(material.pop("fixtureSecret"),validate=True))
    try:
        sealed=bytes(crypt(ephemeral,True))
    finally:
        ephemeral[:]=bytes(len(ephemeral))
    source=dict(scope)
    calls=[]
    blob_reads=[]
    mode="good"
    correct_start=None
    def observation(requested):
        nonlocal_mode=mode
        calls.append(json.loads(requested)["action"])
        if nonlocal_mode=="reuseStart":
            return correct_start
        actual=requested if nonlocal_mode!="changedArgv" else wire(dict(json.loads(requested),argvSha256="0"*64))
        observer.stdin.write(wire(dict(scope=scope,pendingPermit=b64encode(actual).decode("ascii")))+b"\n")
        observer.stdin.flush()
        signed=b64decode(observer.stdout.readline().strip(),validate=True)
        if nonlocal_mode=="lostAdmission":
            source["activeSha256"]="0"*64
        return signed

    def read_blob():
        blob_reads.append(True)
        return sealed

    def verify_token():
        assert reality()==token

    def bind():
        def factory(reader):
            return _bind_vault(node=NODE,node_sha256=NODE_PIN,blob_sha256=sha256(sealed).hexdigest(),
                operator_public=material["operatorPublic"],read_sealed=read_blob,
                read_authorized=reader,verify_token=verify_token)
        return _bind_transaction(scope=scope,observer_public=material["observerPublic"],
            observer_sha256=material["observerSha256"],operator_public=material["operatorPublic"],
            read_live=lambda:dict(source),request_observation=observation,make_vault=factory)

    stage=bind()
    refuse(lambda:stage(close),"ZTF_VAULT_TRANSACTION_SCOPE")
    assert not calls and not blob_reads
    stage=bind()
    signcheck(start,stage(start),material["operatorPublic"])
    signcheck(close,stage(close),material["operatorPublic"])
    refuse(lambda:stage(close),"ZTF_VAULT_TRANSACTION_SCOPE")
    assert calls==["START_NATIVE","CLOSE_NATURAL"] and len(blob_reads)==2

    mode="changedArgv"
    stage=bind()
    refuse(lambda:stage(start),"ZTF_VAULT_OBSERVATION")
    refuse(lambda:stage(start),"ZTF_VAULT_TRANSACTION_FENCED")
    assert len(blob_reads)==2

    mode="lostAdmission"
    refuse(lambda:bind()(start),"ZTF_VAULT_TRANSACTION_ADMISSION")
    assert len(blob_reads)==2
    source.update(scope)

    mode="good"
    stage=bind()
    signcheck(start,stage(start),material["operatorPublic"])
    correct_start=observation(start)
    mode="reuseStart"
    refuse(lambda:stage(close),"ZTF_OBSERVER_PERMIT")
    assert len(blob_reads)==3
    observer.stdin.close()
    assert observer.wait(timeout=4)==0 and not observer.stderr.read()

print(json.dumps(dict(nominalActionsVerified=2,independentObserverProcess=True,
    vaultDPAPI=True,closeBeforeStartRefused=True,replayedPermitRefused=True,
    changedArgvBeforeBlobRefused=True,admissionLossBeforeBlobRefused=True,crossPhaseObservationRefused=True,
    productionServiceStarted=False,pixInsightStarted=False,nativeAdmission=False)))
