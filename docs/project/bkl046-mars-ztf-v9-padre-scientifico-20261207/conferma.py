"""Serve the handoff receipt once to the process identity retained by the launcher."""
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import re
import secrets

OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
PIPE_PREFIX = r"\\.\pipe\BKL046-MARS-PIPE-"
PIN = re.compile(r"[a-f0-9]{64}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(record):
    return json.dumps(record, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def endpoint_for(nonce):
    require(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{32}", nonce), "ZTF_HANDOFF_NONCE")
    return PIPE_PREFIX + digest(("BKL046-ZTF-HANDOFF:"+nonce).encode("ascii"))[:32]


def peer_pid(pipe):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    get = kernel.GetNamedPipeClientProcessId
    get.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG))
    get.restype = wintypes.BOOL
    pid = wintypes.ULONG()
    if not get(pipe.fileno(), ctypes.byref(pid)):
        raise ctypes.WinError(ctypes.get_last_error())
    return pid.value


class HandoffConfirmation:
    def __init__(self, *, scope, proof, admitted, signed_plan_endpoints):
        require(set(scope) == {"operation","reservation","request","session","subjectSha256"} and
                scope["operation"] == OPERATION and scope["session"] == admitted["session"] and
                scope["reservation"] == admitted["reservation"] and
                admitted["operation"] == OPERATION,"ZTF_HANDOFF_SCOPE")
        require(set(proof) == {"entrySha256","bindingSha256","resolvedPlanSha256","descriptorSha256","root","nonce"} and
                all(isinstance(proof[key],str) and PIN.fullmatch(proof[key])
                    for key in ("entrySha256","bindingSha256","resolvedPlanSha256","descriptorSha256")),
                "ZTF_HANDOFF_PROOF")
        self.endpoint = endpoint_for(proof["nonce"])
        require(self.endpoint not in signed_plan_endpoints,"ZTF_HANDOFF_PIPE_ALIAS")
        self._scope = dict(scope)
        self._admitted = dict(admitted)
        self._proof = dict(proof)
        self._used = False
        self._request = wire(dict(schema="BKL046_ZTF_HANDOFF_REQUEST_V1",scope=self._scope,proof=self._proof))
        self._receipt = wire(dict(schema="BKL046_ZTF_HANDOFF_ACCEPTED_V1",
                                  requestSha256=digest(self._request),token=secrets.token_hex(32)))
        require(0 < len(self._request) <= 2048 and 0 < len(self._receipt) <= 2048, "ZTF_HANDOFF_BOUNDS")

    def launch_pin(self):
        return dict(endpoint=self.endpoint, receiptSha256=digest(self._receipt))

    def confirm(self, pipe, *, original, read_live, verify_held):
        require(not self._used,"ZTF_HANDOFF_CONFIRMATION_REPLAY")
        self._used = True

        def verify():
            original.check()
            require(original.session == self._scope["session"] and peer_pid(pipe) == original.pid,
                    "ZTF_HANDOFF_FOREIGN_PEER")
            require(read_live() == self._admitted,"ZTF_HANDOFF_ADMISSION_DRIFT")
            require(verify_held(original) == self._proof,"ZTF_HANDOFF_CUSTODY_DRIFT")
            original.check()

        verify()
        require(pipe.poll(3),"ZTF_HANDOFF_REQUEST_TIMEOUT")
        require(pipe.recv_bytes(2048) == self._request,"ZTF_HANDOFF_REQUEST_MISMATCH")
        verify()
        pipe.send_bytes(f"{len(self._receipt):04x}".encode("ascii")+self._receipt)
