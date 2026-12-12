"""Exchange independent SPFC custody proof on the same attested duplex pipe."""
from hashlib import sha256
import json
import re
from time import monotonic

from duplex import DuplexAttestation

class SpfcDuplex(DuplexAttestation):
    def __init__(self, listener, original_peer, *, custody, verify_product, nonce, descriptor_sha256, seconds=2, artifact_inventory=None):
        super().__init__(listener,original_peer,nonce=nonce,descriptor_sha256=descriptor_sha256,seconds=seconds)
        self._custody=custody
        self._verify_product=verify_product
        self._spfc={}
        self._artifact_inventory=artifact_inventory

    def before_reply(self,slot,deadline):
        field=slot["field"]
        if self._fenced or field in self._spfc or field not in ("Orion","M20") or (
                field=="M20" and not self._continuation_sent):
            raise ValueError("DECAM_SPFC_PIPE_ORDER")
        self._fenced=True
        def remaining():
            value=min(deadline-monotonic(),self._seconds)
            if value<=0:
                raise ValueError("DECAM_SPFC_PIPE_DEADLINE")
            return value
        if self._connection is None:
            if field!="Orion":
                raise ValueError("DECAM_SPFC_PIPE_FIRST_FIELD")
            self._connection=self._listener.accept(remaining())
        self._peer.check_spfc(self._connection,field)
        if not self._connection.poll(remaining()):
            raise ValueError("DECAM_SPFC_PIPE_DEADLINE")
        wire=self._connection.recv_bytes(4096)
        claim=json.loads(wire)
        size=claim.get("byteLength")
        pin=claim.get("xisfSha256")
        expected=dict(slot,nonce=self._nonce,descriptorSha256=self._descriptor,
                      schema="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",byteLength=size,xisfSha256=pin)
        if (type(size) is not int or not 1<=size<=80*1024**2 or not isinstance(pin,str)
                or re.fullmatch("[0-9a-f]{64}",pin) is None or wire!=canonical(expected)):
            raise ValueError("DECAM_SPFC_PIPE_CLAIM")
        self._peer.check_spfc(self._connection,field)
        if self._artifact_inventory is not None:
            self._artifact_inventory.register_before_mgc(slot,size,pin)
        proof=self._custody.verify_before_mgc(slot,size,pin,self._verify_product)
        self._peer.check_spfc(self._connection,field)
        payload=canonical(dict(schema="BKL046_DECAM_SPFC_CUSTODY_PROOF_V1",claimSha256=sha256(wire).hexdigest(),proof=proof))
        if not 0<len(payload)<=2048:
            raise ValueError("DECAM_SPFC_PIPE_PROOF_SIZE")
        remaining()
        self._connection.send_bytes(f"{len(payload):04x}".encode("ascii")+payload)
        self._peer.check_spfc(self._connection,field)
        self._spfc[field]=(size,pin)
        self._fenced=False
        return True

    def authenticate(self,slot,raw):
        claim=self._spfc.get(slot["field"])
        if claim is None:
            raise ValueError("DECAM_SPFC_PIPE_PROOF_REQUIRED")
        image=json.loads(raw)["artifacts"]["calibratedImage"]
        if type(image.get("byteLength")) is not int or (image.get("byteLength"),image.get("sha256"))!=claim:
            self._fenced=True
            raise ValueError("DECAM_SPFC_PIPE_FINAL_PIN")
        return super().authenticate(slot,raw)

def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")