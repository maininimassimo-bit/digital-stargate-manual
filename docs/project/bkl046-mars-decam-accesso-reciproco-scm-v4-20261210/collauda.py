"""Exercise the ACL against the real Windows process object of this test."""

from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy


ROOT = Path(__file__).parent
ACCESS = ROOT / "accesso.py"
API = runpy.run_path(str(ACCESS))
CANDIDATE = runpy.run_path(str(ROOT / "reciproco.py"))
DISPATCHER = runpy.run_path(str(ROOT / "dispatcher.py"))
WIN = runpy.run_path(str(ROOT.parent / "BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/collauda.py"))


def exercise():
    assert sha256(ACCESS.read_bytes()).hexdigest() == CANDIDATE["ACCESS_PIN"]
    assert sha256((ROOT / "reciproco.py").read_bytes()).hexdigest() == DISPATCHER["RECIPROCAL_PIN"]
    alice = "S-1-5-21-1-2-3-43211"
    other = "S-1-5-21-1-2-3-43212"
    grant = CANDIDATE["_grant"]
    refuse, checked = WIN["refuse"], WIN["checked"]

    with ExitStack() as stack:
        handle = API["open_process"](API["QUERY_AND_WAIT"] | API["READ_CONTROL"], False, os.getpid())
        checked(handle)
        stack.callback(API["close_handle"], handle)
        own = API["facts"](handle)
        assert own["session"] > 0
        tokens = []
        for sid in (alice, other):
            pointer = API["P"]()
            checked(API["parse_sid"](sid, ct.byref(pointer)))
            stack.callback(API["free"], pointer)
            tokens.append(WIN["restrictive_token"](stack, pointer))
        actor, stranger = tokens
        original = API["read_acl"](handle, stack)[1]
        assert not WIN["access"](handle, actor, API["QUERY_AND_WAIT"])
        refuse(lambda: CANDIDATE["grant_observer"](ROOT, {
            "retain_operator": runpy.run_path(str(ROOT.parent /
                "BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py"))["retain_operator"],
        }, "a" * 64, alice, lambda: {}), "DECAM_OPERATOR_TOKEN_SCOPE")

        def failed_lease():
            raise ValueError("LEASE_LOST")

        refuse(lambda: grant(API, alice, own["session"], failed_lease), "LEASE_LOST")
        assert API["read_acl"](handle, stack)[1] == original
        assert grant(API, alice, own["session"], lambda: None)
        assert not grant(API, alice, own["session"], lambda: None)
        assert WIN["access"](handle, actor, API["QUERY_AND_WAIT"])
        assert not WIN["access"](handle, stranger, API["QUERY_AND_WAIT"])
        for permission in (1, 2, 0x20, API["READ_CONTROL"], API["WRITE_DAC"]):
            assert not WIN["access"](handle, actor, permission)
        print(json.dumps({"actualProcessDacl": True, "queryAndWaitOnly": True,
                          "differentRestrictedSidRefused": True, "ordinaryTokenProductionEntryRefused": True,
                          "leaseLostBeforeMutationRefused": True, "idempotent": True,
                          "sessionZeroServiceStarted": False, "admissionRequested": False,
                          "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    exercise()
