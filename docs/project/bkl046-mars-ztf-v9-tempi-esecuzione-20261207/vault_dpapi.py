"""Sign one bounded Orion/M20 permit with a CurrentUser DPAPI operator key."""
from base64 import b64decode
import csv
from hashlib import file_digest,sha1,sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import ctypes as ct
from ctypes import wintypes as w

from conferma import OPERATION, require, wire
from fonte_r4 import identity, open_record

HERE=Path(__file__).parent
LEGACY=HERE/"dpapi-precedente.py"
LEGACY_PIN="8e30087cc6df17997508a47cf668c12190878e2439876ca23de13444d71061a2"
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
COMMON={"schema","action","operation","reservation","session","slot","bindingSha256",
        "sessionNonce","operatorGrantSha256","notBeforeMs","expiresAtMs"}
EXTRA={
    "START_NATIVE":{"entrySha256","profileSlot","startupScriptSha256","argvSha256"},
    "CLOSE_NATURAL":{"request","nonce","descriptorSha256","terminalSha256","frameSha256","pid","hwnd","creationFiletime"},
}
PIN=re.compile(r"[a-f0-9]{64}")
_precise=ct.WinDLL("kernel32").GetSystemTimePreciseAsFileTime
_precise.argtypes=(ct.POINTER(w.FILETIME),)
_precise.restype=None


def utc_ms():
    """Match Node's precise UTC sampling on this Windows host."""
    raw=w.FILETIME()
    _precise(ct.byref(raw))
    ticks=raw.dwHighDateTime<<32|raw.dwLowDateTime
    return (ticks-116444736000000000)//10000


def primitives():
    raw=LEGACY.read_bytes()
    require(sha256(raw).hexdigest()==LEGACY_PIN,"ZTF_VAULT_PRIMITIVES_PIN")
    result={"__name__":"dpapi_primitives","__file__":str(LEGACY)}
    exec(compile(raw,str(LEGACY),"exec"),result)
    return result["crypt"],result["reality"],result["SIGN"]


def validate_body(raw):
    require(type(raw) is bytes and 0<len(raw)<=4096,"ZTF_VAULT_BODY_SIZE")
    body=json.loads(raw)
    require(type(body) is dict and wire(body)==raw,"ZTF_VAULT_CANONICAL_BODY")
    action=body.get("action")
    require(action in EXTRA and set(body)==COMMON|EXTRA[action] and
        body["schema"]=="ZTF_SCIENCE_ACTION_PERMIT_V1" and body["operation"]==OPERATION and
        type(body["slot"]) is int and body["slot"]==1 and
        type(body["session"]) is int and body["session"]>0 and
        re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",body["reservation"]) and
        re.fullmatch(r"[a-f0-9]{32}",body["sessionNonce"]) and
        all(isinstance(value,str) and PIN.fullmatch(value) for name,value in body.items() if name.endswith("Sha256")),
        "ZTF_VAULT_BODY_SCOPE")
    now=utc_ms()
    start,end=body["notBeforeMs"],body["expiresAtMs"]
    require(type(start) is int and type(end) is int and 0<start<=now<end and end-start<=10000,"ZTF_VAULT_TIME")
    if action=="START_NATIVE":
        require(type(body["profileSlot"]) is int and 2<=body["profileSlot"]<=256,"ZTF_VAULT_PROFILE")
    else:
        require(all(type(body[key]) is int and body[key]>0 for key in ("pid","hwnd")) and
            re.fullmatch(r"[1-9][0-9]{0,19}",body["creationFiletime"]) and
            re.fullmatch(r"[a-f0-9]{32}",body["nonce"]) and
            re.fullmatch(r"[A-Za-z0-9_-]{1,128}",body["request"]),"ZTF_VAULT_CLOSE_SCOPE")
    return body


def service_token(expected_service,reality):
    require(expected_service=="DSGMarsV13Operator" and os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED",
            "ZTF_VAULT_SERVICE")
    require(reality()==(0,True),"ZTF_VAULT_RESTRICTED_SESSION")
    utility=Path(os.environ["SystemRoot"])/"System32"/"whoami.exe"
    result=subprocess.run([str(utility),"/user","/fo","csv","/nh"],capture_output=True,check=True,timeout=3)
    records=list(csv.reader(result.stdout.decode("ascii").splitlines()))
    expected="S-1-5-80-"+"-".join(map(str,struct.unpack("<5I",
        sha1(expected_service.upper().encode("utf-16le")).digest())))
    require(len(records)==1 and len(records[0])==2 and records[0][1]==expected,"ZTF_VAULT_SERVICE_SID")


def _bind_vault(*, node, node_sha256, read_sealed, blob_sha256, operator_public,
                read_authorized, verify_token):
    """The protected service supplies pinned storage and an independent observation."""
    crypt,_,sign_js=primitives()
    require(PIN.fullmatch(blob_sha256) and PIN.fullmatch(node_sha256) and
        callable(read_sealed) and callable(read_authorized) and callable(verify_token),"ZTF_VAULT_CONFIG")
    used=set()
    failed=False

    def sign(raw):
        nonlocal failed
        require(not failed,"ZTF_VAULT_FENCED")
        key=frame=None
        try:
            body=validate_body(raw)
            action=body["action"]
            require(action not in used and (action=="START_NATIVE" or used=={"START_NATIVE"}),
                    "ZTF_VAULT_ORDER")
            verify_token()
            require(read_authorized()==raw,"ZTF_VAULT_OBSERVATION")
            used.add(action)
            sealed=read_sealed()
            require(type(sealed) is bytes and 0<len(sealed)<=2048 and sha256(sealed).hexdigest()==blob_sha256,
                    "ZTF_VAULT_BLOB_PIN")
            before=identity(node)
            with open_record(node) as stream:
                require(file_digest(stream,"sha256").hexdigest()==node_sha256 and identity(node)==before,
                        "ZTF_VAULT_NODE_PIN")
                key=crypt(sealed,False)
                require(0<len(key)<=128,"ZTF_VAULT_KEY_SIZE")
                frame=bytearray(struct.pack("<I",len(key)))
                frame.extend(key)
                frame.extend(raw)
                system=os.environ["SystemRoot"]
                result=subprocess.run([str(node),"-e",sign_js],input=frame,
                    env={"SystemRoot":system,"WINDIR":system},capture_output=True,check=True,timeout=3,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                require(identity(node)==before,"ZTF_VAULT_NODE_DRIFT")
            require(not result.stderr and 0<len(result.stdout)<=1024,"ZTF_VAULT_RESPONSE")
            reply=json.loads(result.stdout)
            require(set(reply)=={"publicKey","signature"} and reply["publicKey"]==operator_public,
                    "ZTF_VAULT_OPERATOR_KEY")
            signature=b64decode(reply["signature"],validate=True)
            require(len(signature)==64,"ZTF_VAULT_SIGNATURE")
            verify_token()
            require(read_authorized()==raw,"ZTF_VAULT_OBSERVATION_DRIFT")
            validate_body(raw)
            return signature
        except BaseException:
            failed=True
            raise
        finally:
            if key is not None:
                key[:]=bytes(len(key))
            if frame is not None:
                frame[:]=bytes(len(frame))
    return sign


def bind_service_vault(*, read_sealed, blob_sha256, operator_public, read_authorized):
    _,reality,_=primitives()
    def verify():
        service_token("DSGMarsV13Operator",reality)
    verify()
    return _bind_vault(node=NODE,node_sha256=NODE_PIN,read_sealed=read_sealed,
        blob_sha256=blob_sha256,operator_public=operator_public,
        read_authorized=read_authorized,verify_token=verify)
