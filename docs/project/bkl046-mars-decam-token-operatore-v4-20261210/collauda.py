"""Verify the role gate with actual ordinary/restricted tokens and mock facts."""

import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
token = runpy.run_path(str(ROOT / "token_operatore.py"))


def rejected(function, reason):
    try:
        function()
    except ValueError as error:
        if str(error) != reason:
            raise
    else:
        raise AssertionError(f"Unexpected acceptance: {reason}")


def actual_restricted():
    signature, security = token["signature"], token["security"]
    attrs = token["SidAttributes"]
    create = signature(security, "CreateRestrictedToken",
                       [w.HANDLE, w.DWORD, w.DWORD, ct.c_void_p, w.DWORD, ct.c_void_p,
                        w.DWORD, ct.POINTER(attrs), ct.POINTER(w.HANDLE)], w.BOOL)
    parse_sid = signature(security, "ConvertStringSidToSidW", [w.LPCWSTR, ct.POINTER(ct.c_void_p)], w.BOOL)
    ordinary = w.HANDLE()
    if not token["open_process_token"](token["current_process"](), 10, ct.byref(ordinary)):
        raise ct.WinError(ct.get_last_error())
    try:
        initial = token["observe"](ordinary)
        sid = ct.c_void_p()
        if not parse_sid(initial["user"], ct.byref(sid)):
            raise ct.WinError(ct.get_last_error())
        try:
            group = attrs(sid.value, 0)
            sample = w.HANDLE()
            if not create(ordinary, 1, 0, None, 0, None, 1, ct.byref(group), ct.byref(sample)):
                raise ct.WinError(ct.get_last_error())
            try:
                limited = token["observe"](sample)
                if limited["restricted"] is not True or initial["user"] not in limited["restrictedSids"]:
                    raise ValueError("Native restricted token readback differs")
                rejected(lambda: token["verify"](limited, limited["session"]), "DECAM_OPERATOR_TOKEN_SCOPE")
                return {"restrictionObserved": True, "accountPreserved": limited["user"] == initial["user"],
                        "restrictedTokenUsedForExecution": False, "ordinarySession": initial["session"]}
            finally:
                token["close"](sample)
        finally:
            token["free"](sid)
    finally:
        token["close"](ordinary)


def main():
    rejected(token["require_current_token"], "DECAM_OPERATOR_TOKEN_SCOPE")

    def try_custody_boundary():
        with token["retain_operator"]("1" * 64):
            raise AssertionError("Interactive token crossed the custody boundary")

    rejected(try_custody_boundary, "DECAM_OPERATOR_TOKEN_SCOPE")
    restricted_proof = actual_restricted()
    sid = token["OPERATOR_SID"]
    good = {"user": sid, "restrictedSids": [sid], "restricted": True, "session": 0, "type": 1}
    verify = token["verify"]
    verify(good, 0)
    malformed = [dict(good, user="S-1-5-18"), dict(good, restrictedSids=[]),
                 dict(good, restricted=False), dict(good, session=1), dict(good, type=2)]
    for candidate in malformed:
        rejected(lambda: verify(candidate, 0), "DECAM_OPERATOR_TOKEN_SCOPE")
    rejected(lambda: verify(good, 2), "DECAM_OPERATOR_TOKEN_SCOPE")
    print(json.dumps({"schema": "BKL046_DECAM_OPERATOR_TOKEN_QUALIFICATION_V1",
                      "ordinaryTokenRejected": True, "nativeRestrictedTokenRejected": True,
                      "custodyBoundaryRejected": True,
                      "nativeRestrictedObservation": restricted_proof, "fixtureRefusals": 6,
                      "productionTokenObserved": False, "serviceStarted": False,
                      "vaultOpened": False, "admissionRequested": False}, indent=2))


if __name__ == "__main__":
    main()
