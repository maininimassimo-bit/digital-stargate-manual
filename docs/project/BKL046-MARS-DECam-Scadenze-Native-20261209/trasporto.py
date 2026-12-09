"""Verify three ordered DECam replies on the admitted original Windows pipe."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import re
from time import monotonic
from types import MappingProxyType


ARMS = ("original", "gradientOnly", "gradientAndSources")
SCOPE = {"operation", "reservation", "session", "request", "nonce", "descriptorSha256"}
HEX = re.compile("[a-f0-9]{64}")
SCHEMA = "BKL046_DECAM_DIFFERENTIAL_OUTPUT_FRAME_V1"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def kernel_client_pid(connection):
    api = ctypes.WinDLL("kernel32", use_last_error=True).GetNamedPipeClientProcessId
    api.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG)]
    api.restype = wintypes.BOOL
    pid = wintypes.ULONG()
    if not api(connection.fileno(), ctypes.byref(pid)):
        raise ctypes.WinError(ctypes.get_last_error())
    return pid.value


class DifferentialPeer:
    def __init__(self, connection, producer, *, scope, launch_facts, invocations, input_pins, assert_admitted):
        require(set(scope) == SCOPE and type(scope["session"]) is int and scope["session"] > 0
                and all(isinstance(scope[k], str) and 0 < len(scope[k]) <= 200 for k in SCOPE-{"session"})
                and re.fullmatch("[a-f0-9]{32}", scope["nonce"])
                and HEX.fullmatch(scope["descriptorSha256"]), "DECAM_DIFFERENTIAL_SCOPE")
        require(set(launch_facts) == {"pid", "creationFiletime", "session", "exe"}
                and type(launch_facts["pid"]) is int and launch_facts["pid"] > 0
                and type(launch_facts["session"]) is int and launch_facts["session"] == scope["session"]
                and isinstance(launch_facts["creationFiletime"], str) and launch_facts["creationFiletime"].isdigit()
                and isinstance(launch_facts["exe"], str) and launch_facts["exe"], "DECAM_DIFFERENTIAL_PROCESS")
        require(set(invocations) == set(ARMS) and set(input_pins) == set(ARMS)
                and all(isinstance(value, str) and 0 < len(value) <= 200 for value in invocations.values())
                and all(isinstance(value, str) and HEX.fullmatch(value) for value in input_pins.values())
                and len(set(invocations.values())) == len(ARMS) and len(set(input_pins.values())) == len(ARMS),
                "DECAM_DIFFERENTIAL_ARM_PLAN")
        self._scope = MappingProxyType(dict(scope))
        self._launch_facts = MappingProxyType(dict(launch_facts))
        self._invocations = dict(invocations)
        self._pinned_inputs = dict(input_pins)
        self._admitted = assert_admitted
        self._producer = producer
        self._connection = connection
        self._next = 0
        self._fenced = False
        self._check_live()

    def _check_live(self):
        require(self._admitted(self._scope) is True, "DECAM_DIFFERENTIAL_ADMISSION")
        require(self._producer.observe() == self._launch_facts, "DECAM_DIFFERENTIAL_ORIGINAL_CHANGED")
        require(kernel_client_pid(self._connection) == self._launch_facts["pid"], "DECAM_DIFFERENTIAL_WRONG_CLIENT")

    def authenticate(self, arm, *, calibrated_sha256, reply_bytes, seconds=3):
        require(not self._fenced and self._next < len(ARMS) and ARMS[self._next] == arm and 0 < seconds <= 5,
                "DECAM_DIFFERENTIAL_ORDER")
        self._fenced = True
        require(isinstance(calibrated_sha256, str) and HEX.fullmatch(calibrated_sha256)
                and type(reply_bytes) is bytes and 0 < len(reply_bytes) <= 65536,
                "DECAM_DIFFERENTIAL_EXPECTED_REPLY")
        deadline = monotonic()+seconds
        self._check_live()
        expected = canonical(dict(self._scope, schema=SCHEMA, field="Orion", arm=arm,
                                  invocation=self._invocations[arm], sequence=self._next+1,
                                  inputFitsSha256=self._pinned_inputs[arm], calibratedSha256=calibrated_sha256,
                                  replySha256=sha256(reply_bytes).hexdigest()))
        require(self._connection.poll_until(deadline,self._check_live), "DECAM_DIFFERENTIAL_DEADLINE")
        raw = self._connection.recv_bytes(4096)
        require(raw == expected, "DECAM_DIFFERENTIAL_FRAME_BINDING")
        self._check_live()
        self._next += 1
        self._fenced = False
        return {"frameSha256": sha256(raw).hexdigest(), "arm": arm, "sequence": self._next}
