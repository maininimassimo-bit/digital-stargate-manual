"""Sign one orientation observation sequence with a CurrentUser DPAPI key."""
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import struct
import subprocess
from threading import Lock

from conferma import PIN, require, wire
from fonte_r4 import from_pairs, identity, open_record, record_identity
from ingresso_padre import local_facts
from vault_dpapi import NODE, NODE_PIN, primitives, utc_ms
from verifica import OPERATION

_BODY = {"schema", "admission", "claim", "requestSha256", "observedAtMs", "expiresAtMs"}
_SIGN = r"""
const assert=require("node:assert/strict");
const fs=require("node:fs");
const crypto=require("node:crypto");
const frame=fs.readFileSync(0);
try{
  const privateLength=frame.readUInt16BE(0);
  const publicLength=frame.readUInt16BE(2);
  assert(privateLength>0&&privateLength<=128&&publicLength>0&&publicLength<=128&&frame.length>4+privateLength+publicLength);
  const end=4+privateLength+publicLength;
  const key=crypto.createPrivateKey({key:frame.subarray(4,4+privateLength),type:"pkcs8",format:"der"});
  assert(key.asymmetricKeyType==="ed25519");
  const derived=crypto.createPublicKey(key).export({type:"spki",format:"der"});
  assert(derived.equals(frame.subarray(4+privateLength,end)));
  const signature=crypto.sign(null,frame.subarray(end),key);
  process.stdout.write(signature);
}catch{
  process.exitCode=41;
}finally{
  frame.fill(0);
}
"""


@contextmanager
def bind_observer_signing(*, path, blob_sha256, public_der, public_sha256,
                         admitted, claim, read_live):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and path.suffix == ".dpapi" and
            PIN.fullmatch(blob_sha256) and type(public_der) is bytes and 0 < len(public_der) <= 128 and
            sha256(public_der).hexdigest() == public_sha256 and admitted["operation"] == OPERATION and
            admitted["session"] == local_facts()["session"] and admitted["session"] > 0 and
            claim["action"] == "ACQUIRE" and PIN.fullmatch(claim["claimSha256"]) and
            read_live() == admitted, "ZTF_OBSERVER_SIGNER_SCOPE")
    crypt, _, _ = primitives()
    live_record, live_claim = dict(admitted), dict(claim)
    binary_id = identity(NODE)
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    verified, fenced, active = set(), False, True
    lock = Lock()
    with open_record(NODE) as executable:
        require(record_identity(os.fstat(executable.fileno())) == binary_id and
                file_digest(executable, "sha256").hexdigest() == NODE_PIN and identity(NODE) == binary_id,
                "ZTF_OBSERVER_SIGNER_RUNTIME")

        def sign(raw):
            nonlocal fenced
            require(lock.acquire(blocking=False), "ZTF_OBSERVER_SIGNER_BUSY")
            private = frame = None
            try:
                require(active and not fenced and len(verified) < 3 and type(raw) is bytes and
                        0 < len(raw) <= 4096 and read_live() == live_record, "ZTF_OBSERVER_SIGNER_FENCED")
                body = json.loads(raw, object_pairs_hook=from_pairs)
                require(type(body) is dict and set(body) == _BODY and wire(body) == raw and
                        body["schema"] == "BKL046_ZTF_ORIENTATION_OBSERVER_PERMIT_V1" and
                        body["admission"] == live_record and body["claim"] == live_claim and
                        PIN.fullmatch(body["requestSha256"]), "ZTF_OBSERVER_SIGNER_BODY")
                request = body["requestSha256"]
                require(request not in verified, "ZTF_OBSERVER_SIGNER_REPLAY")
                issued, expires = body["observedAtMs"], body["expiresAtMs"]
                require(type(issued) is int and type(expires) is int and
                        issued <= utc_ms() < expires and 0 < expires-issued <= 5000,
                        "ZTF_OBSERVER_SIGNER_TIME")
                blob_id = identity(path)
                with open_record(path) as sealed:
                    raw_blob = sealed.read(2049)
                    require(0 < len(raw_blob) <= 2048 and sha256(raw_blob).hexdigest() == blob_sha256 and
                            record_identity(os.fstat(sealed.fileno())) == blob_id == identity(path),
                            "ZTF_OBSERVER_SIGNER_DPAPI_PIN")
                    private = crypt(raw_blob, False)
                    require(0 < len(private) <= 128, "ZTF_OBSERVER_SIGNER_PRIVATE_SIZE")
                    frame = bytearray(struct.pack(">HH",len(private),len(public_der)))
                    frame.extend(private)
                    frame.extend(public_der)
                    frame.extend(raw)
                    result = subprocess.run([str(NODE), "-e", _SIGN], input=frame, env=env, capture_output=True,
                                            timeout=3, creationflags=subprocess.CREATE_NO_WINDOW)
                require(result.returncode == 0 and not result.stderr and len(result.stdout) == 64,
                        "ZTF_OBSERVER_SIGNER_KEY_OR_RESULT")
                require(utc_ms() < expires and read_live() == live_record and identity(NODE) == binary_id,
                        "ZTF_OBSERVER_SIGNER_DRIFT")
                verified.add(request)
                return result.stdout
            except BaseException:
                fenced = True
                raise
            finally:
                if private is not None:
                    private[:] = bytes(len(private))
                if frame is not None:
                    frame[:] = bytes(len(frame))
                lock.release()

        try:
            yield sign
        finally:
            with lock:
                active = False
