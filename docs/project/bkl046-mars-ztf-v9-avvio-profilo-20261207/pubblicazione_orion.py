from hashlib import sha256
import json
from time import monotonic

def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


class OrionPublication:
    def __init__(self, connection, *, binding, verify_peer, verify_held, deadline):
        self.connection = connection
        self.binding = dict(binding)
        self.verify_peer = verify_peer
        self.verify_held = verify_held
        self.deadline = deadline
        self.used = False
        self.accepted = False

    def _time(self):
        left = min(self.deadline-monotonic(),5)
        if left <= 0:
            raise TimeoutError("ZTF_ORION_RECEIPT_TIMEOUT")
        return left

    def _peer(self):
        if self.verify_peer(self.binding) is not True:
            raise ValueError("ZTF_ORION_PEER_UNVERIFIED")

    def _read(self):
        self._peer()
        if not self.connection.poll(self._time()):
            raise TimeoutError("ZTF_ORION_RECEIPT_TIMEOUT")
        payload = self.connection.recv_bytes(4096)
        self._peer()
        return payload

    def accept(self, expected):
        if self.used:
            raise ValueError("ZTF_ORION_RECEIPT_REPLAY")
        self.used = True
        claim = self._read()
        candidate = {**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_CLAIM_V2"}
        for role in ("baseline","model","treatment","gaia"):
            pin = expected[role]
            candidate[role+"Sha256"]=pin["sha256"]
            candidate[role+"Bytes"]=pin["byteLength"]
        if claim != wire(candidate):
            raise ValueError("ZTF_ORION_CLAIM_DIFFERS")
        proof = self.verify_held(self.binding, expected)
        if proof.get("gaia") != expected["gaia"]:
            raise ValueError("ZTF_ORION_GAIA_CUSTODY_DIFFERS")
        if (proof.get("treatmentSha256") != expected["treatment"]["sha256"] or
                proof.get("pixels") != 9461760 or proof.get("gridSamples") != 1089):
            raise ValueError("ZTF_ORION_CUSTODY_PROOF_DIFFERS")
        self._peer()
        payload = wire({**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_PROOF_V2",
                        "claimSha256":digest(claim),"treatmentSha256":expected["treatment"]["sha256"],
                        "treatmentBytes":expected["treatment"]["byteLength"],"comparedPixels":9461760,"wcsSamples":1089})
        self._time()
        if not 0 < len(payload) <= 2048:
            raise ValueError("ZTF_ORION_PROOF_BOUNDS")
        self.connection.send_bytes(f"{len(payload):04x}".encode("ascii")+payload)
        wanted = wire({**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_PROOF_READ_V2",
                       "proofSha256":digest(payload),"treatmentSha256":expected["treatment"]["sha256"]})
        if self._read() != wanted:
            raise ValueError("ZTF_ORION_PROOF_READ_DIFFERS")
        self._peer()
        self.proof_sha256 = digest(payload)
        self.accepted = True
        return True

