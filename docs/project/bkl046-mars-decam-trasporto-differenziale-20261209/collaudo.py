"""Use the real local Win32 pipe and a separate QFile client in a fixture."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from trasporto import ARMS, SCHEMA, DifferentialPeer, canonical, kernel_client_pid


QT_RUNTIME = r"C:\Program Files\DSG-MARS-UI-v11\qt-runtime"
QFILE_CLIENT = r"""
import sys
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QCoreApplication, QFile, QIODevice
app=QCoreApplication([])
pipe=QFile(sys.argv[2])
flags=QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered
assert pipe.open(flags),pipe.errorString()
for line in sys.stdin.buffer:
    if line==b"finish\n": break
    data=bytes.fromhex(line.decode())
    assert pipe.write(data)==len(data),pipe.errorString()
    assert pipe.flush(),pipe.errorString()
pipe.close()
"""


def load(file, pin):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Fixed dependency differs: {file.name}")
    namespace = {"__name__": file.stem, "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), namespace)
    return namespace


def stop_fixture(child):
    if child.poll() is None:
        child.kill()
        child.wait(timeout=5)


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        if str(exc) != reason:
            raise
    else:
        raise AssertionError(f"Expected {reason}")


def exercise(case, pipe_factory, process_handle, pins):
    endpoint = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
    with ExitStack() as stack:
        listener = stack.enter_context(pipe_factory(endpoint))
        listener.begin_accept()
        child = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", "-u", "-c", QFILE_CLIENT, QT_RUNTIME, endpoint],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
        stack.callback(stop_fixture, child)
        handle = stack.enter_context(process_handle(child.pid))
        facts = handle.observe()
        scope = {"operation": "fixture-operation", "reservation": uuid4().hex, "session": facts["session"],
                 "request": uuid4().hex, "nonce": uuid4().hex, "descriptorSha256": "1"*64}
        invocations = {arm: uuid4().hex for arm in ARMS}
        connection = listener.accept(4)
        assert kernel_client_pid(connection) == child.pid
        allowed = True
        if case == "wrong-client":
            other = stack.enter_context(subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
            stack.callback(stop_fixture, other)
            selected = stack.enter_context(process_handle(other.pid))
            reject(lambda: DifferentialPeer(connection, selected, scope=scope, launch_facts=selected.observe(),
                       invocations=invocations, input_pins=pins, assert_admitted=lambda _: True),
                   "DECAM_DIFFERENTIAL_WRONG_CLIENT")
            return "DECAM_DIFFERENTIAL_WRONG_CLIENT"
        peer = DifferentialPeer(connection, handle, scope=scope, launch_facts=facts,
                                invocations=invocations, input_pins=pins, assert_admitted=lambda _: allowed)

        def send(raw):
            child.stdin.write(raw.hex().encode("ascii") + b"\n")
            child.stdin.flush()

        for sequence, arm in enumerate(ARMS, 1):
            reply = canonical({"fixture": True, "arm": arm, "sequence": sequence})
            product = sha256(b"product:" + reply).hexdigest()
            body = dict(scope, schema=SCHEMA, field="Orion", arm=arm, invocation=invocations[arm],
                        sequence=sequence, inputFitsSha256=pins[arm], calibratedSha256=product,
                        replySha256=sha256(reply).hexdigest())
            expected = None
            supplied = reply
            if sequence == 2:
                if case == "crossed-arm":
                    body["arm"] = "original"
                    expected = "DECAM_DIFFERENTIAL_FRAME_BINDING"
                elif case == "crossed-input":
                    body["inputFitsSha256"] = pins["original"]
                    expected = "DECAM_DIFFERENTIAL_FRAME_BINDING"
                elif case == "altered-reply":
                    supplied += b" "
                    expected = "DECAM_DIFFERENTIAL_FRAME_BINDING"
                elif case == "wrong-calibrated-product":
                    body["calibratedSha256"] = "0"*64
                    expected = "DECAM_DIFFERENTIAL_FRAME_BINDING"
                elif case == "lost-admission":
                    allowed = False
                    expected = "DECAM_DIFFERENTIAL_ADMISSION"
            wire = canonical(body)
            send(wire)

            def receive():
                return peer.authenticate(arm, calibrated_sha256=product, reply_bytes=supplied)

            if expected:
                reject(receive, expected)
                reject(receive, "DECAM_DIFFERENTIAL_ORDER")
                break
            proof = receive()
            assert proof == {"frameSha256": sha256(wire).hexdigest(), "arm": arm, "sequence": sequence}
        if case == "success":
            reject(receive, "DECAM_DIFFERENTIAL_ORDER")
        assert kernel_client_pid(connection) == child.pid and handle.observe() == facts
        child.stdin.write(b"finish\n")
        child.stdin.flush()
        assert child.wait(timeout=5) == 0, child.stderr.read().decode(errors="replace")
        return "THREE_ARMS" if case == "success" else expected


def main(output, manifest):
    raw = manifest.read_bytes()
    if sha256(raw).hexdigest() != "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f":
        raise ValueError("Frozen experiment manifest differs")
    data = json.loads(raw)
    pins = {"original": data["original"]["sha256"]} | {arm: record["sha256"]
                                                        for arm, record in data["variants"].items()}
    base = Path("O:/")
    pipe = load(base / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
    handle = load(base / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                  "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    cases = ("success", "crossed-arm", "crossed-input", "altered-reply",
             "wrong-calibrated-product", "lost-admission", "wrong-client")
    result = {"cases": {case: exercise(case, pipe, handle, pins) for case in cases},
              "transport": "Win32 local message pipe with kernel client PID and Qt QFile",
              "admissionSimulated": True, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
