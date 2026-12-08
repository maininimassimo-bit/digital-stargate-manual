"""Bind the protected signer's observation requests to one local observer process."""
import ctypes as ct
from ctypes import wintypes as w
from time import monotonic

from conferma import peer_pid, require
from fonte_r4 import kernel
from pipe_locale import LocalPipe
from vault_sonda import ACTIONS

server_pid = kernel.GetNamedPipeServerProcessId
server_pid.argtypes = (w.HANDLE, ct.POINTER(w.ULONG))
server_pid.restype = w.BOOL


def _check(pipe, witness, *, server, check):
    witness.check()
    if server:
        pid = w.ULONG()
        require(bool(server_pid(pipe.fileno(), ct.byref(pid))) and pid.value == witness.pid,
                "ZTF_PROBE_OBSERVER_PIPE_PEER")
    else:
        require(peer_pid(pipe) == witness.pid, "ZTF_PROBE_OBSERVER_PIPE_PEER")
    require(check() is True, "ZTF_PROBE_OBSERVER_PIPE_SCOPE")


def serve_observer(pipe, *, issuer, check, observe, seconds):
    """Serve the three requests in order, then relinquish the single-use pipe."""
    require(0 < seconds <= 120, "ZTF_PROBE_OBSERVER_PIPE_DEADLINE")

    def guard():
        _check(pipe, issuer, server=False, check=check)

    deadline = monotonic() + seconds
    def check_waiting():
        issuer.check()
        require(check() is True, "ZTF_PROBE_OBSERVER_PIPE_SCOPE")

    pipe.accept_until(deadline, check_waiting)
    guard()
    for _ in ACTIONS:
        raw = pipe.read_until(deadline, guard)
        reply = observe(raw)
        guard()
        require(monotonic() < deadline, "ZTF_PROBE_OBSERVER_PIPE_DEADLINE")
        pipe.send_bytes(reply)
    require(pipe.read_until(deadline, guard) == b"OBSERVATION_COMPLETE",
            "ZTF_PROBE_OBSERVER_PIPE_ACK")


class ObserverChannel:
    """Hold the same verified server connection for all three vault operations."""
    def __init__(self, address, *, observer, check, seconds=5):
        require(0 < seconds <= 5, "ZTF_PROBE_OBSERVER_PIPE_DEADLINE")
        self._observer, self._check, self._seconds = observer, check, seconds
        self._remaining = len(ACTIONS)
        self._pipe = LocalPipe(address, client=True)
        try:
            self._guard()
        except BaseException:
            self.close()
            raise

    def _guard(self):
        _check(self._pipe, self._observer, server=True, check=self._check)

    def close(self):
        self._pipe.close()
        self._remaining = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __call__(self, raw):
        require(self._remaining > 0, "ZTF_PROBE_OBSERVER_PIPE_ORDER")
        try:
            deadline = monotonic() + self._seconds
            self._guard()
            self._pipe.send_bytes(raw)
            reply = self._pipe.read_until(deadline, self._guard)
            self._remaining -= 1
            if self._remaining == 0:
                self._pipe.send_bytes(b"OBSERVATION_COMPLETE")
            return reply
        except BaseException:
            self.close()
            raise
