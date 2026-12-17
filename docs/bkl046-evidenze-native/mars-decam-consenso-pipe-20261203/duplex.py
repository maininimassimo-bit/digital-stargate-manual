"""Send the parent's Orion acceptance over the already attested connection."""
from hashlib import sha256
import json

class DuplexAttestation:
    def __init__(self, listener, original_peer, *, nonce, descriptor_sha256, seconds=2):
        if not 0 < seconds <= 5:
            raise ValueError("DECAM_DUPLEX_DEADLINE")
        self._listener = listener
        self._peer = original_peer
        self._nonce = nonce
        self._descriptor = descriptor_sha256
        self._seconds = seconds
        self._connection = None
        self._orion = None
        self._continuation_sent = False
        self._fenced = False

    def authenticate(self, slot, raw):
        if self._fenced or type(raw) is not bytes or not raw:
            raise ValueError("DECAM_DUPLEX_FENCED")
        self._fenced = True
        field = slot["field"]
        if self._connection is None:
            if field != "Orion":
                raise ValueError("DECAM_DUPLEX_FIRST_FIELD")
            self._connection = self._listener.accept(self._seconds)
        if field == "M20" and not self._continuation_sent:
            raise ValueError("DECAM_DUPLEX_CONTINUATION_REQUIRED")
        digest = sha256(raw).hexdigest()
        self._peer.authenticate(
            self._connection, field=field, invocation=slot["invocation"],
            reply_sha256=digest, seconds=self._seconds,
        )
        if field == "Orion":
            self._orion = {
                **{key: slot[key] for key in ("operation", "reservation", "session", "request")},
                "nonce": self._nonce, "descriptorSha256": self._descriptor,
                "replySha256": digest, "decision": "MODEL_REVIEWED", "stage": 1, "nextStage": 2,
            }
        self._fenced = False
        return True

    def publish_acceptance(self, packet):
        if self._fenced or self._orion is None or self._continuation_sent:
            raise ValueError("DECAM_DUPLEX_CONTINUATION_ORDER")
        self._fenced = True
        if dict(packet) != self._orion or any(type(packet[k]) is not type(v) for k,v in self._orion.items()):
            raise ValueError("DECAM_DUPLEX_CONTINUATION_BINDING")
        self._peer.check_continuation(self._connection)
        # Fixed ASCII length permits exact-size reads on the client.
        payload = json.dumps(self._orion, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        raw = payload.encode("ascii")
        if not 0 < len(raw) <= 2048:
            raise ValueError("DECAM_DUPLEX_CONTINUATION_SIZE")
        self._connection.send_bytes(f"{len(raw):04x}".encode("ascii") + raw)
        self._peer.check_continuation(self._connection)
        self._continuation_sent = True
        self._fenced = False
        return True