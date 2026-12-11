
"""Sign only pinned lab material across the four phases with a CurrentUser DPAPI key of a restricted lab service."""
import base64
import csv
import ctypes as ct
from ctypes import wintypes as w
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer")
PYTHON = RUNTIME / "python/python.exe"
NODE = RUNTIME / "node.exe"
PINS = (
    (PYTHON, "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"),
    (NODE, "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"),
)
GENERATE = """
const c=require('node:crypto');
const raw=c.generateKeyPairSync('ed25519').privateKey.export({format:'der',type:'pkcs8'});
try { process.stdout.write(raw) } finally { raw.fill(0) }
"""
SIGN = """
const c=require('node:crypto'),fs=require('node:fs');
const data=fs.readFileSync(0);
try {
  const size=data.readUInt32LE(0);
  const privateKey=c.createPrivateKey({key:data.subarray(4,4+size),format:'der',type:'pkcs8'});
  if(privateKey.asymmetricKeyType!=='ed25519')throw Error('LAB_DPAPI_KEY_TYPE');
  const publicKey=c.createPublicKey(privateKey).export({format:'der',type:'spki'}).toString('base64');
  const body=data.subarray(4+size);
  const signature=body.length?c.sign(null,body,privateKey).toString('base64'):null;
  process.stdout.write(JSON.stringify({publicKey,signature}));
}finally{data.fill(0);}
"""

def need(value, message):
    if not value:
        raise ValueError(message)

class Blob(ct.Structure):
    _fields_ = [("length", w.DWORD), ("data", ct.POINTER(ct.c_ubyte))]


def crypt(raw, seal):
    crypt32 = ct.WinDLL("crypt32", use_last_error=True)
    name = "CryptProtectData" if seal else "CryptUnprotectData"
    call = getattr(crypt32, name)
    call.argtypes = [ct.POINTER(Blob), ct.c_void_p, ct.c_void_p, ct.c_void_p,
                     ct.c_void_p, w.DWORD, ct.POINTER(Blob)]
    call.restype = w.BOOL
    local_free = ct.WinDLL("kernel32", use_last_error=True).LocalFree
    local_free.argtypes, local_free.restype = [w.HLOCAL], w.HLOCAL
    buffer = (ct.c_ubyte * len(raw)).from_buffer_copy(raw)
    source, result = Blob(len(raw), buffer), Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN; LOCAL_MACHINE is deliberately absent.
        if not call(ct.byref(source), None, None, None, None, 1, ct.byref(result)):
            raise ct.WinError(ct.get_last_error())
        need(0 < result.length <= 2048, "LAB_DPAPI_LENGTH")
        return bytearray(ct.string_at(result.data, result.length))
    finally:
        ct.memset(buffer, 0, len(raw))
        if result.data:
            ct.memset(result.data, 0, result.length)
            local_free(ct.cast(result.data, w.HLOCAL))


def emit(path, value):
    with path.open("xb") as file:
        file.write(value)
        file.flush()
        os.fsync(file.fileno())


def reality():
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    session = w.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(), ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    adv = ct.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    adv.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)]
    adv.IsTokenRestricted.argtypes = [w.HANDLE]
    token = w.HANDLE()
    if not adv.OpenProcessToken(kernel.GetCurrentProcess(), 8, ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        return session.value, bool(adv.IsTokenRestricted(token))
    finally:
        kernel.CloseHandle(token)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()


PHASES = ("grant", "ready", "close-grant", "close-review", "complete")
OPERATION = "BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001"
PROTOCOL = "BKL046_MARS_REVIEW_PROVIDER_V1"
HEX64 = re.compile(r"[a-f0-9]{64}")


def validate_body(raw, phase, root):
    # This file is provisioned in the lab service's read-only code root by the controller.
    # No path or pin in the request can redirect the policy lookup.
    with (root / "expected-lab-signatures.json").open("rb") as stream:
        policy_raw = stream.read(4097)
    need(0 < len(policy_raw) <= 4096, "LAB_DPAPI_POLICY_SIZE")
    policy = json.loads(policy_raw)
    need(type(policy) is dict and set(policy) == {"schema", "scope", "output"} and
         policy["schema"] == "BKL046_MARS_DPAPI_EXACT_LAB_PHASES_V1", "LAB_DPAPI_POLICY_SCOPE")
    scope = policy["scope"]
    need(type(scope) is dict and set(scope) == {"subjectSha256", "requestId", "sessionNonce"} and
         HEX64.fullmatch(scope["subjectSha256"]) and
         all(re.fullmatch(r"[a-f0-9]{32}", scope[key]) for key in ("requestId", "sessionNonce")) and
         policy["output"] == str(root / "result" / "decision"), "LAB_DPAPI_TEST_SCOPE")
    need(phase in PHASES, "LAB_DPAPI_PHASE")
    # The protected controller publishes each phase pin once, after its predecessors exist.
    with (root / "expected-pins" / (phase + ".sha256")).open("rb") as stream:
        pin = stream.read(65)
    need(re.fullmatch(rb"[a-f0-9]{64}", pin) and sha(raw).encode("ascii") == pin, "LAB_DPAPI_BODY_PIN")

    body = json.loads(raw)
    need(isinstance(body, dict), "LAB_DPAPI_BODY")
    if phase == "grant":
        need(body.get("schema") == "MARS_FORMAT_OPERATOR_GRANT_V1" and body.get("operation") == OPERATION and
             body.get("sessionNonce") == scope["sessionNonce"] and body.get("maxStarts") == 1 and
             body.get("actions") == ["ACQUIRE", "START_NATIVE", "CLOSE_NATURAL", "RELEASE"], "LAB_DPAPI_GRANT_SCOPE")
    elif phase in ("ready", "complete"):
        ready = phase == "ready"
        need(set(body) == {"protocol", "phase", "challenge", "scope", "output", "qualification", "commitSha256"} and
             body["protocol"] == PROTOCOL and body["phase"] == phase.upper() and body["scope"] == scope and
             body["output"] == policy["output"] and HEX64.fullmatch(body["challenge"]), "LAB_DPAPI_IPC_SCOPE")
        if ready:
            need(body["commitSha256"] is None and
                 body["qualification"] == json.loads((root / "desktop-refresh.json").read_bytes()),
                 "LAB_DPAPI_READY_SCOPE")
        else:
            need(body["qualification"] is None and isinstance(body["commitSha256"], str) and
                 HEX64.fullmatch(body["commitSha256"]), "LAB_DPAPI_COMPLETE_SCOPE")
    else:
        identity = body if phase == "close-grant" else body.get("request")
        schema = "MARS_FORMAT_CLOSE_GRANT_V2" if phase == "close-grant" else "MARS_FORMAT_CLOSE_UI_REVIEW_V2"
        need(body.get("schema") == schema and isinstance(identity, dict) and
             identity.get("operation") == OPERATION and identity.get("action") == "CLOSE_NATURAL" and
             identity.get("sessionNonce") == scope["sessionNonce"] and identity.get("request") == scope["requestId"],
             "LAB_DPAPI_CLOSE_SCOPE")

def main():
    need(len(sys.argv)==4,"LAB_DPAPI_ARGS")
    mode,service,binding=sys.argv[1:]
    need(mode in ("enroll", *PHASES) and re.fullmatch(r"DsgMarsPipeTrial[0-9a-f]{12}",service),"LAB_DPAPI_SCOPE")
    suffix=service[-12:]
    root=Path("C:/Program Files/DSG-MARS-PipeLab-"+suffix)
    need(Path(__file__).parent==root and root.resolve(strict=True)==root and
         Path(sys.executable)==PYTHON and os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED",
         "LAB_DPAPI_NAMESPACE")
    for path,pin in PINS:
        with path.open("rb") as stream:
            need(hashlib.file_digest(stream,"sha256").hexdigest()==pin,"LAB_DPAPI_RUNTIME_PIN")
    system=Path(os.environ["SystemRoot"])
    opts=dict(env={"SystemRoot":str(system),"WINDIR":str(system)},capture_output=True,check=True,
              timeout=3,creationflags=subprocess.CREATE_NO_WINDOW)
    account=subprocess.run([str(system/"System32/whoami.exe"),"/user","/fo","csv","/nh"],**opts).stdout
    rows=list(csv.reader(io.StringIO(account.decode("ascii"))))
    sid="S-1-5-80-"+"-".join(map(str,struct.unpack("<5I",hashlib.sha1(service.upper().encode("utf-16le")).digest())))
    session,restricted=reality()
    need(len(rows)==1 and rows[0][1]==sid and session==0 and restricted,"LAB_DPAPI_TOKEN")
    result=root/"result"
    key=result/"operator-lab-key.dpapi"
    raw=None
    frame=None
    try:
        if mode=="enroll":
            need(binding=="-" and not key.exists(),"LAB_DPAPI_ENROLL_EXISTS")
            raw=bytearray(subprocess.run([str(NODE),"-e",GENERATE],**opts).stdout)
            need(0<len(raw)<=128,"LAB_DPAPI_KEY_SIZE")
            sealed=crypt(raw,True)
            emit(key,sealed)
            body=b""
        else:
            need(re.fullmatch(r"[a-f0-9]{64}",binding),"LAB_DPAPI_BLOB_BINDING")
            with key.open("rb") as stream:
                sealed=stream.read(2049)
            need(0<len(sealed)<=2048 and sha(sealed)==binding,"LAB_DPAPI_BLOB_PIN")
            body=sys.stdin.buffer.read(24577)
            need(0<len(body)<=24576,"LAB_DPAPI_BODY_LENGTH")
            validate_body(body,mode,root)
            raw=crypt(sealed,False)
            need(0<len(raw)<=128,"LAB_DPAPI_KEY_SIZE")
        frame=bytearray(struct.pack("<I",len(raw)))
        frame.extend(raw)
        frame.extend(body)
        signed=subprocess.run([str(NODE),"-e",SIGN],input=frame,**opts)
        need(not signed.stderr,"LAB_DPAPI_NODE_DIAGNOSTIC")
        info=json.loads(signed.stdout)
        info.update(mode=mode,blobSha256=sha(sealed),pid=os.getpid(),session=session,restricted=restricted,sid=sid,
                    bodySha256=sha(body) if body else None)
        print(json.dumps(info,sort_keys=True),flush=True)
    finally:
        if raw is not None:
            raw[:]=bytes(len(raw))
        if frame is not None:
            frame[:]=bytes(len(frame))


if __name__=="__main__":
    main()
