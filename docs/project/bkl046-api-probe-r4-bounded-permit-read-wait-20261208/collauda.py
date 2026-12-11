from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def module(name):
    file = ROOT / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


builder = module("permesso")
writer = module("pubblica")


def verify(operation, node, mode):
    operation.mkdir()
    raw = b"sentinel();"
    roles = ("statistics", "uint16-frame", "pair-statistics", "adapter", "compatibility-probe", "owner")
    sources = [dict(role=role, raw=raw if index == 0 else b"/* fixture */") for index, role in enumerate(roles)]
    for src in sources:
        src["sha256"] = sha256(src["raw"]).hexdigest()
    binding = dict(operationRef=operation.name, sessionNonce="a"*32,
                   planSha256="b"*64, implementationSha256="c"*64)
    code, token = builder.entry(sources, binding, operation.as_posix(), deadline_ms=int(time.time()*1000)+20000,
                               maximum_seconds=12, wait_seconds=2)
    entry = operation / "entry.js"
    entry.write_bytes(code)
    observed = operation / "first-open-denied"
    target = operation / writer.FINAL
    original = writer.rename_without_replace
    child = None
    outcome = None

    def wait_for_denial():
        deadline = time.monotonic() + 5
        while not observed.is_file() and child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        assert observed.is_file(), "the reader did not see a real open denial"

    def read_child():
        text, error = child.communicate(timeout=6)
        assert child.returncode == 0 and not error, error
        return json.loads(text)

    def publish_then_hold(files, handle, destination):
        nonlocal child, outcome
        original(files, handle, destination)
        assert target.is_file(), "renamed file not present"
        child = subprocess.Popen([str(node), str(ROOT / "testimone.cjs"), str(entry), str(observed),
                                  "close-failure" if mode == "closeFailure" else "none"],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        wait_for_denial()
        if mode == "cancel":
            (operation / "cancel.json").touch(exist_ok=False)
        if mode in ("persistent", "closeFailure", "cancel"):
            outcome = read_child()

    writer.rename_without_replace = publish_then_hold
    try:
        value = bytes([token[0] ^ 1]) + token[1:] if mode == "corrupt" else token
        writer.publish(operation, value, lambda: True)
        if outcome is None:
            outcome = read_child()
    finally:
        writer.rename_without_replace = original
        if child is not None and child.poll() is None:
            child.kill()
            child.communicate(timeout=5)
    expected = {"released":None, "persistent":"CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED",
                "cancel":"CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED",
                "closeFailure":"FIXTURE_FILE_CLOSE", "corrupt":"CAL_API_EFFECTS_PERMIT_PIN"}
    accepted = mode == "released"
    successful_read = mode in ("released", "corrupt")
    assert outcome["error"] == expected[mode] and outcome["effects"] == outcome["owner"] == int(accepted), outcome
    assert outcome["abandoned"] >= 1 and outcome["read"] == int(successful_read), outcome
    assert outcome["closed"] == outcome["abandoned"] + outcome["read"], outcome
    return dict(realOpenDenied=True, eachAttemptClosedOnce=True, readAttemptsAfterOpen=outcome["read"],
                scientificEntryInvoked=accepted, terminalError=outcome["error"])


def main(node, scratch, output):
    assert scratch.drive=="O:" and scratch.is_dir() and node.name.casefold()=="node.exe" and not output.exists()
    outcomes = {}
    with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-reader-window-") as directory:
        for index, mode in enumerate(("released", "persistent", "cancel", "closeFailure", "corrupt"), 1):
            outcomes[mode] = verify(Path(directory) / f"{index:032x}", node, mode)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_PERMIT_READER_EXCLUSIVE_WAIT_V1",
                   "cases":outcomes, "nativePjsrRuntimeTested":False, "pixInsightStarted":False,
                   "nativeAdmissionRequested":False}, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
