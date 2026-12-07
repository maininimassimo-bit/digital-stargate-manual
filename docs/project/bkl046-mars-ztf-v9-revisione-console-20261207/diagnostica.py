"""Bind an independent signed console classification to the native M20 attempt."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

FAMILY="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
ATLAS_SHA256="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
PIN=re.compile(r"[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def digest(value):
    return sha256(value).hexdigest()


def b64(value):
    return b64encode(value).decode("ascii")


def canonical(record):
    return json.dumps(record,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))


def review_statement(expected,window,review,console,*,descriptor_sha256,signed_binding_sha256):
    need(expected.get("operation")==FAMILY and expected.get("field")=="M20" and
         expected.get("stage")=="POST_SPFC_BEFORE_MGC" and expected.get("channel")=="R" and
         expected.get("atlasSha256")==ATLAS_SHA256 and
         isinstance(expected.get("continuationStartSha256"),str) and PIN.fullmatch(expected["continuationStartSha256"])
         and PIN.fullmatch(descriptor_sha256) and PIN.fullmatch(signed_binding_sha256),"M20_DIAG_NATIVE_SCOPE")
    need(type(expected.get("processCreationFiletime")) is int and expected["processCreationFiletime"]>0 and
         type(expected.get("pid")) is int and 0<expected["pid"]<2**32 and
         type(expected.get("session")) is int and 0<expected["session"]<2**32,"M20_DIAG_NATIVE_PROCESS")
    keys=("reservation","request","invocation")
    need(all(isinstance(expected.get(key),str) and re.fullmatch(r"[!-~]{1,128}",expected[key]) for key in keys),
         "M20_DIAG_RUN_SCOPE")
    need(set(window)=={"startOrdinal","endOrdinal"} and type(window["startOrdinal"]) is type(window["endOrdinal"]) is int and
         0<window["startOrdinal"]<window["endOrdinal"]<=2**53-1,"M20_DIAG_WINDOW")
    need(type(console) is bytes and 0<len(console)<=1024**2 and set(review)=={
         "classification","consoleSha256","excerptSha256","offset","length"} and
         review["classification"]=="EXPLICIT_NO_ATLAS_COVERAGE","M20_DIAG_CLASSIFICATION")
    offset,length=review["offset"],review["length"]
    need(type(offset) is type(length) is int and offset>=0 and 0<length<=8192 and offset+length<=len(console),
         "M20_DIAG_RANGE")
    excerpt=console[offset:offset+length]
    need(review["consoleSha256"]==digest(console) and review["excerptSha256"]==digest(excerpt),
         "M20_DIAG_CONSOLE_PIN")
    body={key:expected[key] for key in (*keys,"operation","field","stage","channel","session","pid",
                    "atlasSha256","continuationStartSha256")}
    body.update(window,**review,processCreationFiletime=str(expected["processCreationFiletime"]),
                descriptorSha256=descriptor_sha256,signedBindingSha256=signed_binding_sha256)
    return body,excerpt


class SignedDiagnostic:
    def __init__(self, *, verifier, verifier_sha256, node, node_sha256, trust, trust_sha256,
                 envelope, console, descriptor_sha256, signed_binding_sha256, read_live, evidence=None):
        self._verifier=Path(verifier)
        self._node=Path(node)
        self._verifier_sha=verifier_sha256
        self._node_sha=node_sha256
        self._trust=bytes(trust)
        self._trust_sha=trust_sha256
        self._envelope=bytes(envelope)
        self._console=bytes(console)
        self._descriptor=descriptor_sha256
        self._binding=signed_binding_sha256
        self._read_live=read_live
        self._evidence={} if evidence is None else dict(evidence)

    def __call__(self,expected,window,review,excerpt):
        body,observed=review_statement(expected,window,review,self._console,descriptor_sha256=self._descriptor,
            signed_binding_sha256=self._binding)
        need(observed==excerpt and not (body.keys() & self._evidence.keys()),"M20_DIAG_EXCERPT")
        body.update(self._evidence)
        need(self._read_live(expected,window) is True,"M20_DIAG_REVIEW_AUTHORITY")
        need(digest(self._verifier.read_bytes())==self._verifier_sha and
             digest(self._node.read_bytes())==self._node_sha,"M20_DIAG_RUNTIME")
        request=canonical(dict(trust=b64(self._trust),trustSha256=self._trust_sha,
            envelope=b64(self._envelope),expected=body))
        result=subprocess.run([str(self._node),str(self._verifier)],input=request.encode("ascii"),
            capture_output=True,timeout=10)
        need(len(result.stdout)<=1024 and not result.stderr,"M20_DIAG_VERIFIER_RESULT")
        response=json.loads(result.stdout)
        need(result.returncode==0 and response=={"verified":True},response.get("reason","M20_DIAG_VERIFIER_RESULT"))
        need(self._read_live(expected,window) is True,"M20_DIAG_REVIEW_AUTHORITY")
        return True
