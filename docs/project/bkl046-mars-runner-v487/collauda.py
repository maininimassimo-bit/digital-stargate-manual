"""Exercise the transaction in temporary local directories, with no SCM calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

entry = Path(__file__).with_name("transazione.py")
txn = runpy.run_path(str(entry))
marker = txn["DISPATCH"]
terminal = txn["TERMINAL"]
intent = b"historical-intent-fixture"
old_hash = sha256(intent).hexdigest()


def child(root, mode):
    candidate = {
        "attempt": "d7597be6-63a1-44ed-a20d-2b387bdc1b31",
        "reservation": "4cbfc473-7bd6-4314-a58c-92728127a9e8",
        "schema": "BKL046_MARS_RECOVERY_DESIGN_V1",
        "priorStartExclusionProven": False, "dispatchAuthorized": False, "pixInsightAuthorized": False,
        "activeAndAcquiredSha256": "a" * 64, "originalSha256": "b" * 64,
        "historicalIntentSha256": old_hash, "observedBootId": 24,
    }

    def publish(path, raw):
        with path.open("xb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        return sha256(path.read_bytes()).hexdigest()

    def before_marker():
        if mode == "before-marker":
            os._exit(38)

    def before_start():
        if mode == "after-marker":
            os._exit(39)

    def dispatch():
        publish(root / "simulated-start", b"fixture dispatch")
        if mode == "after-start":
            os._exit(40)

    def observe(start):
        start()
        return {
            "readyFiletime": 22, "dispatchFiletime": 23, "observedStopFiletime": 26,
            "observation": {
                "state": "Stopped", "exitCode": 0, "serviceExit": 0,
                "process": {"pid": 7, "session": 0, "bootId": 24, "sequence": "10", "createdFiletime": "25"},
            },
        }

    def bind(earliest, observation, boot, stop):
        row = {
            "attemptSha256": old_hash, "activeSha256": "a" * 64, "resultSha256": "c" * 64,
            "observedProcess": observation["process"], "observedStopFiletime": str(stop),
        }
        if mode == "wrong-binder":
            row["observedProcess"] = {**row["observedProcess"], "pid": 8}
        raw = txn["encode"](row)
        return raw, sha256(raw).hexdigest()

    deadline = time.monotonic() + 8
    while not (root / "go").exists():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixture barrier")
        time.sleep(0.01)
    try:
        # Both contenders use the real CreateNew semantics at the legacy marker path.
        txn["run"](root, candidate, prerequisites=lambda: (intent, "fixture", 21),
                   guard_before_marker=before_marker, guard_before_start=before_start,
                   guard_before_terminal=lambda: None, observe=observe, dispatch=dispatch,
                   bind_result=bind, publish=publish, read=Path.read_bytes)
    except FileExistsError as exc:
        if Path(exc.filename) == root / marker:
            return 17
        raise
    except ValueError as exc:
        if str(exc) == "RECOVERY_BINDER_SCOPE":
            return 18
        raise
    return 0


def main():
    def launch(root, mode):
        return subprocess.Popen([sys.executable, "-I", "-S", "-B", __file__, str(root), mode])

    with tempfile.TemporaryDirectory(prefix="mars-recovery-fixture-") as raw:
        scratch = Path(raw)
        race = scratch / "race"
        race.mkdir()
        contenders = [launch(race, "ok"), launch(race, "ok")]
        (race / "go").touch()
        assert sorted(proc.wait(timeout=12) for proc in contenders) == [0, 17]
        done = json.loads((race / terminal).read_bytes())
        mark = json.loads((race / marker).read_bytes())
        assert done["attempt"] == mark["attempt"] and done["reservation"] == mark["reservation"]
        assert done["dispatchMarkerSha256"] == sha256((race / marker).read_bytes()).hexdigest()
        assert done["boundReceiptSha256"] == sha256(done["boundReceiptUtf8"].encode()).hexdigest()
        cases = {}
        for mode, code, marker_exists, dispatched in (
            ("before-marker", 38, False, False), ("after-marker", 39, True, False),
            ("after-start", 40, True, True), ("wrong-binder", 18, True, True)
        ):
            root = scratch / mode
            root.mkdir()
            (root / "go").touch()
            assert launch(root, mode).wait(timeout=12) == code
            assert (root / marker).exists() is marker_exists
            assert (root / "simulated-start").exists() is dispatched
            assert not (root / terminal).exists()
            if marker_exists:
                marker_before = (root / marker).read_bytes()
                assert launch(root, "ok").wait(timeout=12) == 17
                assert (root / marker).read_bytes() == marker_before and not (root / terminal).exists()
            cases[mode] = code
        print(json.dumps({"contenders": 2, "committed": 1, "negativeCases": cases,
                          "productionAdapterTested": False, "serviceStarted": False,
                          "pixInsightStarted": False}, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        raise SystemExit(child(Path(sys.argv[1]), sys.argv[2]))
    main()