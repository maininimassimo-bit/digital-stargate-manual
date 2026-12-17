"""Publish DECam stage replies and acknowledge only verified continuations."""

from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic

from trasporto import ARMS, HEX, DifferentialPeer, canonical, require


def strict_object(items):
    result = dict(items)
    require(len(items) == len(result), "DECAM_DIFFERENTIAL_DUPLICATE_KEY")
    return result


def reject_nonfinite(_):
    raise ValueError("DECAM_DIFFERENTIAL_NONFINITE")


def decode(raw):
    value = json.loads(raw, object_pairs_hook=strict_object, parse_constant=reject_nonfinite)
    require(type(value) is dict, "DECAM_DIFFERENTIAL_REPLY_OBJECT")
    return value


class DifferentialPublication(DifferentialPeer):
    def __init__(self, *args, directory, assert_directory, verify_artifacts, **kwargs):
        require(callable(assert_directory) and callable(verify_artifacts), "DECAM_DIFFERENTIAL_PUBLICATION_GUARDS")
        self._directory = Path(directory)
        require(self._directory.is_absolute(), "DECAM_DIFFERENTIAL_PUBLICATION_DIRECTORY")
        self._assert_directory = assert_directory
        self._verify_artifacts = verify_artifacts
        self._closed = False
        super().__init__(*args, **kwargs)

    def _guard_publication(self):
        self._check_live()
        require(self._assert_directory(self._directory) is True, "DECAM_DIFFERENTIAL_PUBLICATION_DIRECTORY")

    def _receive(self, deadline):
        self._guard_publication()
        require(monotonic() < deadline and self._connection.poll_until(deadline, self._guard_publication),
                "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")
        raw = self._connection.recv_bytes(4096)
        self._guard_publication()
        require(monotonic() < deadline, "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")
        return raw

    def _send(self, value, *, deadline):
        self._guard_publication()
        require(monotonic() < deadline, "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")
        payload = canonical(value)
        require(0 < len(payload) <= 2048, "DECAM_DIFFERENTIAL_PUBLICATION_ACK_SIZE")
        self._connection.send_bytes(f"{len(payload):04x}".encode("ascii") + payload)
        self._guard_publication()
        require(monotonic() < deadline, "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")

    def _publish_file(self, raw, sequence):
        self._guard_publication()
        temporary = self._directory / f"stage-{sequence}-reply.incoming"
        target = self._directory / f"stage-{sequence}-reply.json"
        stream = temporary.open("xb")
        try:
            with stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            self._guard_publication()
            os.link(temporary, target)
        finally:
            temporary.unlink()
        self._guard_publication()
        return target

    def receive_stage(self, arm, *, request_sha256, calibrated_sha256, seconds=5):
        require(not self._closed and not self._fenced and self._next < len(ARMS)
                and ARMS[self._next] == arm and 0 < seconds <= 240, "DECAM_DIFFERENTIAL_PUBLICATION_ORDER")
        # Consume this stage on any failure, including uncertainty after publication.
        self._closed = True
        require(all(isinstance(value, str) and HEX.fullmatch(value)
                    for value in (request_sha256, calibrated_sha256)), "DECAM_DIFFERENTIAL_PUBLICATION_PIN")
        sequence = self._next+1
        deadline = monotonic()+seconds
        slot = {key: self._scope[key] for key in ("operation", "reservation", "session", "request")}
        slot.update(arm=arm, field="Orion", invocation=self._invocations[arm])
        header_raw = self._receive(deadline)
        header = decode(header_raw)
        length, reply_sha = header.get("byteLength"), header.get("replySha256")
        expected = dict(slot, nonce=self._scope["nonce"], descriptorSha256=self._scope["descriptorSha256"],
                        sequence=sequence, requestSha256=request_sha256, byteLength=length,
                        replySha256=reply_sha, schema="BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1")
        require(type(length) is int and 0 < length <= 65536 and isinstance(reply_sha, str)
                and HEX.fullmatch(reply_sha) and header_raw == canonical(expected),
                "DECAM_DIFFERENTIAL_PUBLICATION_HEADER")
        content = bytearray()
        while len(content) < length:
            block = self._receive(deadline)
            require(0 < len(block) <= length-len(content), "DECAM_DIFFERENTIAL_PUBLICATION_LENGTH")
            content.extend(block)
        raw = bytes(content)
        require(raw.isascii() and sha256(raw).hexdigest() == reply_sha, "DECAM_DIFFERENTIAL_PUBLICATION_DIGEST")
        reply = decode(raw)
        require(reply.get("schema") == "BKL046_DECAM_DIFFERENTIAL_REPLY_V1" and canonical(reply.get("scope")) == canonical(slot)
                and type(reply.get("sequence")) is int and reply["sequence"] == sequence
                and reply.get("nonce") == self._scope["nonce"] and reply.get("descriptorSha256") == self._scope["descriptorSha256"]
                and reply.get("requestSha256") == request_sha256
                and reply.get("artifacts", {}).get("calibratedImage", {}).get("sha256") == calibrated_sha256,
                "DECAM_DIFFERENTIAL_PUBLICATION_BINDING")
        target = self._publish_file(raw, sequence)
        self._send({"schema": "BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1", "arm": arm,
                    "sequence": sequence, "replySha256": reply_sha}, deadline=deadline)
        with target.open("rb") as stream:
            reread = stream.read(65537)
        require(reread == raw, "DECAM_DIFFERENTIAL_PUBLICATION_READBACK")
        remaining = min(5, deadline-monotonic())
        require(remaining > 0, "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")
        proof = self.authenticate(arm, calibrated_sha256=calibrated_sha256, reply_bytes=reread, seconds=remaining)
        self._guard_publication()
        artifacts_verified = self._verify_artifacts(dict(slot), reply)
        require(type(artifacts_verified) is bool, "DECAM_DIFFERENTIAL_ARTIFACT_VERDICT")
        self._guard_publication()
        require(monotonic() < deadline, "DECAM_DIFFERENTIAL_PUBLICATION_DEADLINE")
        evidence = reply.get("evidence", {})
        model = reply.get("artifacts", {}).get("model", {})
        readback = evidence.get("modelReadback") or {}
        model_digest = model.get("sha256")
        model_reviewed = (artifacts_verified and evidence.get("nativeOutcome") == "MODEL_READ_BACK"
                          and readback.get("readWithoutNormalization") is True
                          and isinstance(model_digest, str) and HEX.fullmatch(model_digest) is not None
                          and readback.get("modelSha256") == model_digest)
        if model_reviewed and sequence < len(ARMS):
            self._send(dict(self._scope, arm=arm, sequence=sequence, replySha256=reply_sha,
                            nextArm=ARMS[sequence], nextSequence=sequence+1, decision="MODEL_REVIEWED"), deadline=deadline)
            self._closed = False
        return {"replySha256": reply_sha, "frameSha256": proof["frameSha256"], "arm": arm,
                "sequence": sequence, "artifactsVerified": artifacts_verified, "modelReviewed": model_reviewed}
