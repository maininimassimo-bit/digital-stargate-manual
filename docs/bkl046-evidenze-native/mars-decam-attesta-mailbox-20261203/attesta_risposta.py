"""Bind the exact on-disk mailbox reply to the original process's pipe frame."""
from hashlib import sha256

class ReplyAttestation:
    """The parent owns the listener, opened before launching the original child."""

    def __init__(self, listener, original_peer, *, seconds=2):
        if not 0 < seconds <= 5:
            raise ValueError("DECAM_REPLY_PIPE_DEADLINE")
        self._listener = listener
        self._original_peer = original_peer
        self._seconds = seconds
        self._connection = None
        self._fenced = False

    def authenticate(self, slot, raw):
        if self._fenced or type(raw) is not bytes or not raw:
            raise ValueError("DECAM_REPLY_PIPE_FENCED")
        self._fenced = True
        if self._connection is None:
            if slot["field"] != "Orion":
                raise ValueError("DECAM_REPLY_PIPE_FIRST_FIELD")
            self._connection = self._listener.accept(self._seconds)
        self._original_peer.authenticate(
            self._connection,
            field=slot["field"],
            invocation=slot["invocation"],
            reply_sha256=sha256(raw).hexdigest(),
            seconds=self._seconds,
        )
        self._fenced = False
        return True