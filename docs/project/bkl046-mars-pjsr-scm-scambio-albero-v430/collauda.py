"""Exercise the two real NTFS directory renames with a simulated SCM state."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from scambia import CONTROL, exchange_tree, identity, kernel


CASE = "0123456789abcdef0123456789abcdef"
OLD = b"immutable original probe"
NEW = b"verified staged bootstrap"
PENDING = b"unrelated occupant that must be preserved"
INTENT = b"fixture durable intent"


def run_case(parent, case):
    live = parent / CONTROL
    stage = parent / f"{CONTROL}.stage-{CASE}"
    retired = parent / f"{CONTROL}.probe-{CASE}"
    for path, body in ((live, OLD), (stage, NEW)):
        path.mkdir()
        (path / "payload").write_bytes(body)
    intent = parent / "outside-tree-intent"
    with intent.open("xb") as stream:
        stream.write(INTENT)
        stream.flush()
        os.fsync(stream.fileno())
    original_id, candidate_id = identity(live), identity(stage)
    checks = 0

    def verify_intent():
        if sha256(intent.read_bytes()).digest() != sha256(INTENT).digest():
            raise ValueError("FIXTURE_INTENT_DRIFT")

    def require_disabled():
        nonlocal checks
        checks += 1
        if checks == 2 and case == "service_changed_after_retire":
            raise ValueError("FIXTURE_SERVICE_CHANGED")
        if checks == 2 and case == "destination_occupied_after_retire":
            live.mkdir()
            (live / "payload").write_bytes(PENDING)
        if checks == 1 and case == "intent_altered":
            raise ValueError("FIXTURE_INTENT_DRIFT")

    expected = {
        "success": None,
        "retired_name_collision": "PJSR_TREE_INITIAL_STATE",
        "stage_id_replaced": "PJSR_TREE_INITIAL_STATE",
        "other_device": "PJSR_TREE_DEVICE_OR_IDENTITY",
        "intent_altered": "FIXTURE_INTENT_DRIFT",
        "service_changed_after_retire": "FIXTURE_SERVICE_CHANGED",
        "destination_occupied_after_retire": "PJSR_TREE_BETWEEN_RENAMES",
    }[case]
    if case == "retired_name_collision":
        retired.mkdir()
        (retired / "payload").write_bytes(PENDING)
    if case == "stage_id_replaced":
        stage.rename(parent / "old-stage")
        stage.mkdir()
        (stage / "payload").write_bytes(NEW)
    if case == "other_device":
        candidate_id = (candidate_id[0]+1, *candidate_id[1:])
    kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.CloseHandle.restype = w.BOOL
    handle = kernel.CreateFileW(str(parent), 0x20001, 3, None, 3, 0x02200000, None)
    if handle == ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        try:
            result = exchange_tree(parent, CASE, parent_id=identity(parent), original_id=original_id,
                                   candidate_id=candidate_id, require_disabled=require_disabled,
                                   verify_intent=verify_intent)
        except ValueError as exc:
            assert str(exc) == expected, (case, exc)
        else:
            assert expected is None and result == retired
    finally:
        kernel.CloseHandle(handle)

    assert intent.read_bytes() == INTENT
    if case == "success":
        assert not stage.exists() and identity(live) == candidate_id
        assert (live / "payload").read_bytes() == NEW
    else:
        assert (stage / "payload").read_bytes() == NEW
    if case in {"success", "service_changed_after_retire", "destination_occupied_after_retire"}:
        assert identity(retired) == original_id and (retired / "payload").read_bytes() == OLD
    else:
        assert identity(live) == original_id and (live / "payload").read_bytes() == OLD
    if case == "retired_name_collision":
        assert (retired / "payload").read_bytes() == PENDING
    if case == "destination_occupied_after_retire":
        assert (live / "payload").read_bytes() == PENDING
    if case == "service_changed_after_retire":
        assert not live.exists()
    return {"scenario": case, "outcome": expected or "PLACED", "probePreserved": True}


def run():
    cases = []
    for case in ("success", "retired_name_collision", "stage_id_replaced", "other_device",
                 "intent_altered", "service_changed_after_retire", "destination_occupied_after_retire"):
        with tempfile.TemporaryDirectory(prefix="scambio-", dir=Path(__file__).parent) as root:
            cases.append(run_case(Path(root).resolve(), case))
    print(json.dumps({"host": os.environ["COMPUTERNAME"], "ntfsRename": True,
                      "scmSimulated": True, "serviceMutated": False, "cases": cases},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    run()

