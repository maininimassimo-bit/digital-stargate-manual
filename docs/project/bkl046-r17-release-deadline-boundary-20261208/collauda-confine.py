from pathlib import Path
import importlib.util
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
RESERVATION = "fe07f35f-ab77-430a-87b7-a529f2187768"
EXPIRY = "REPLICA_DEADLINE_REACHED"


def load():
    spec = importlib.util.spec_from_file_location("r4_release_fixture", ROOT / "coordinator.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def exercise(module, folder, scenario):
    records = module.ReleaseRecords(folder, RESERVATION)
    active = folder / "active.json"
    for leaf in records.names:
        records.write(leaf, {"operation": "fixture", "reservation": RESERVATION})
    baseline = {name: (folder / name).read_bytes() for name in records.names}
    order = []
    remaining = 1

    def check():
        order.append("deadline-sample")
        if remaining <= 0:
            raise TimeoutError(EXPIRY)

    def receipt(path, data):
        nonlocal remaining
        order.append("receipt")
        module.write_new(path, data)
        if scenario == "expires_during_receipt":
            remaining = 0

    original = records.api.delete_on_close

    def disposition(handle):
        nonlocal remaining
        order.append("disposition")
        if scenario == "crosses_after_last_sample":
            remaining = 0
        if scenario == "os_rejection":
            raise PermissionError("REPLICA_DISPOSITION_REJECTED")
        original(handle)

    records.api.delete_on_close = disposition
    if scenario == "already_expired":
        remaining = 0
    error = None
    try:
        records.release({"reservation": RESERVATION}, receipt, execution_check=check)
    except (TimeoutError, PermissionError) as caught:
        error = str(caught)
    expected = {
        "normal": (["deadline-sample", "receipt", "deadline-sample", "disposition"], None, False, True),
        "already_expired": (["deadline-sample"], EXPIRY, True, False),
        "expires_during_receipt": (["deadline-sample", "receipt", "deadline-sample"], EXPIRY, True, True),
        "crosses_after_last_sample": (["deadline-sample", "receipt", "deadline-sample", "disposition"], None, False, True),
        "os_rejection": (["deadline-sample", "receipt", "deadline-sample", "disposition"],
                         "REPLICA_DISPOSITION_REJECTED", True, True),
    }[scenario]
    assert (order, error, active.exists(), records.receipt.exists()) == expected
    for name in records.names[1:] + (("active.json",) if active.exists() else ()):
        assert (folder / name).read_bytes() == baseline[name]
    return {"order": order, "error": error, "activeRetained": active.exists(),
            "receiptPresent": records.receipt.exists(), "deadlinePassed": remaining <= 0}


def main():
    module = load()
    cases = {}
    with tempfile.TemporaryDirectory(prefix="DSG-r4-release-boundary-", dir=SCRATCH) as scratch:
        for scenario in ("normal", "already_expired", "expires_during_receipt",
                         "crosses_after_last_sample", "os_rejection"):
            folder = Path(scratch) / scenario
            folder.mkdir()
            cases[scenario] = exercise(module, folder, scenario)
    result = {"schema": "BKL046_R17_RELEASE_DEADLINE_BOUNDARY_REPLICA_V1",
              "scenarios": cases, "canonicalRegistryAccesses": 0, "pixInsightStarted": False,
              "nativeAdmissionRequested": False}
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()

