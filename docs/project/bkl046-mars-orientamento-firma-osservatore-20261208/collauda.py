"""Exercise the sealed observer signer using ephemeral keys and the actual verifier."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

here=Path(__file__).parent
probe=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207/probe")
sys.path[:0]=[str(here),str(probe)]
from conferma import wire
from firma_osservatore import bind_observer_signing
from ingresso_padre import local_facts
from vault_dpapi import NODE, primitives, utc_ms
from verifica import OPERATION

generator = """const c=require("node:crypto");const k=c.generateKeyPairSync("ed25519");console.log(JSON.stringify({
    pub:k.publicKey.export({format:"der",type:"spki"}).toString("base64"),
    pri:k.privateKey.export({format:"der",type:"pkcs8"}).toString("base64")}));"""
session=local_facts()["session"]
assert session>0
admitted=dict(operation=OPERATION,reservation=str(uuid4()),session=session,originalParentPid=100,
              activeSha256="a"*64,originalSha256="b"*64)
claim=dict(action="ACQUIRE",claimSha256="c"*64,sessionNonce=uuid4().hex)
read_live=lambda:admitted
crypt,_,_=primitives()

def key():
    raw=subprocess.run([str(NODE),"-e",generator],capture_output=True,check=True,timeout=10).stdout
    data=json.loads(raw)
    return b64decode(data["pub"]),bytearray(b64decode(data["pri"]))

def reject(expected,action):
    try:
        action()
    except ValueError as exc:
        assert str(exc)==expected,str(exc)
    else:
        raise AssertionError(expected)
    return expected

def message(offset,**changes):
    now=utc_ms()
    body=dict(schema="BKL046_ZTF_ORIENTATION_OBSERVER_PERMIT_V1",admission=admitted,claim=claim,
              requestSha256=sha256(str(offset).encode("ascii")).hexdigest(),observedAtMs=now,expiresAtMs=now+4500)
    body.update(changes)
    return body

public,private=key()
foreign,secondary=key()
secondary[:]=bytes(len(secondary))
with tempfile.TemporaryDirectory(prefix="orientation-observer-signer-",dir="O:/") as folder:
    blob=Path(folder)/"witness.dpapi"
    try:
        blob.write_bytes(crypt(private,True))
    finally:
        private[:]=bytes(len(private))
    options=dict(path=blob,blob_sha256=sha256(blob.read_bytes()).hexdigest(),
                 public_der=public,public_sha256=sha256(public).hexdigest(),
                 admitted=admitted,claim=claim,read_live=read_live)
    with bind_observer_signing(**options) as sign:
        for index in range(3):
            body=message(index)
            signature=sign(wire(body))
            packet=b64encode(wire(dict(body=body,signature=b64encode(signature).decode("ascii")))).decode("ascii")
            request=dict(observerPublic=b64encode(public).decode("ascii"),
                observerSha256=options["public_sha256"],operatorPublic=b64encode(foreign).decode("ascii"),
                requestSha256=body["requestSha256"],admission=admitted,claim=claim,packet=packet)
            test=subprocess.run([str(NODE),str(probe/"verifica-osservazione-sonda.cjs")],
                                input=wire(request),capture_output=True,check=True,timeout=8)
            assert json.loads(test.stdout)["verified"] is True and not test.stderr
        fourth=reject("ZTF_OBSERVER_SIGNER_FENCED",lambda:sign(wire(message(4))))
    with bind_observer_signing(**options) as sign:
        value=wire(message(0))
        assert len(sign(value))==64
        duplicate=reject("ZTF_OBSERVER_SIGNER_REPLAY",lambda:sign(value))
    with bind_observer_signing(**options) as sign:
        foreign_claim=reject("ZTF_OBSERVER_SIGNER_BODY",
            lambda:sign(wire(message(0,claim=dict(claim,claimSha256="0"*64)))))
    with bind_observer_signing(**dict(options,public_der=foreign,public_sha256=sha256(foreign).hexdigest())) as sign:
        wrong_key=reject("ZTF_OBSERVER_SIGNER_KEY_OR_RESULT",lambda:sign(wire(message(0))))
    with bind_observer_signing(**dict(options,blob_sha256="0"*64)) as sign:
        damaged=reject("ZTF_OBSERVER_SIGNER_DPAPI_PIN",lambda:sign(wire(message(0))))
    with bind_observer_signing(**options) as sign:
        expired=reject("ZTF_OBSERVER_SIGNER_TIME",lambda:sign(wire(message(0,expiresAtMs=utc_ms()-1))))

print(json.dumps(dict(verifiedByProductionVerifier=3,fourthRefused=fourth,duplicateRefused=duplicate,
    foreignClaimRefused=foreign_claim,wrongKeyRefused=wrong_key,alteredBlobRefused=damaged,
    expiredRefused=expired,fixtureKey=True,productionKeyRead=False,productionAdmission=False,
    pixInsightStarted=False),indent=2))
