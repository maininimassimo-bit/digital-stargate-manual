"""Extend the parent channel with a same-client SPFC custody handoff."""

from hashlib import sha256
from time import monotonic

from pubblica import DifferentialPublication, decode
from trasporto import ARMS, HEX, canonical, require


class ScientificPipe(DifferentialPublication):
    def __init__(self, *args, hold_spfc, **kwargs):
        require(callable(hold_spfc), "DECAM_DIFFERENTIAL_SPFC_HANDLER")
        self._hold_spfc = hold_spfc
        self._calibrated = {}
        self._spfc_attempted = set()
        super().__init__(*args, **kwargs)

    def receive_spfc(self, arm, *, seconds=5):
        require(not self._closed and not self._fenced and self._next < len(ARMS)
                and ARMS[self._next] == arm and arm not in self._spfc_attempted and 0 < seconds <= 120,
                "DECAM_DIFFERENTIAL_SPFC_ORDER")
        self._spfc_attempted.add(arm)
        self._closed = True
        deadline = monotonic()+seconds
        raw = self._receive(deadline)
        claim = decode(raw)
        length, pin = claim.get("byteLength"), claim.get("xisfSha256")
        scope = {name: self._scope[name] for name in ("operation", "reservation", "session", "request")}
        slot = dict(scope, field="Orion", arm=arm, invocation=self._invocations[arm])
        expected = dict(self._scope, **{key: slot[key] for key in ("field", "arm", "invocation")},
                        schema="BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1", sequence=self._next+1,
                        byteLength=length, xisfSha256=pin)
        require(type(length) is int and 0 < length <= 80*1024**2 and isinstance(pin, str)
                and HEX.fullmatch(pin) and raw == canonical(expected), "DECAM_DIFFERENTIAL_SPFC_CLAIM")
        proof = self._hold_spfc(slot, length, pin)
        require(type(proof) is dict and proof.get("field") == "Orion" and proof.get("arm") == arm
                and proof.get("inputFitsSha256") == self._pinned_inputs[arm] and proof.get("xisfSha256") == pin
                and proof.get("pixelValuesEqual") is True and proof.get("samplesCompared") == 8376324
                and proof.get("wcsKeywordSamples") == 1089, "DECAM_DIFFERENTIAL_SPFC_PROOF")
        self._send({"schema": "BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1",
                    "claimSha256": sha256(raw).hexdigest(), "proof": proof}, deadline=deadline)
        self._calibrated[arm] = pin
        self._closed = False
        return proof

    def receive_stage(self, arm, *, request_sha256, seconds=5):
        require(arm in self._calibrated, "DECAM_DIFFERENTIAL_SPFC_REQUIRED")
        return super().receive_stage(arm, request_sha256=request_sha256,
                                     calibrated_sha256=self._calibrated[arm], seconds=seconds)
