"""Transfer producer replies through a real Qt pipe and publish in an NTFS fixture."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
TRANSPORT = ROOT.parent / "BKL046-MARS-DECam-Trasporto-Differenziale-20261209"
NODE = r"C:\Program Files\DSG-MARS-v12-Signer\node.exe"
SOURCES = {"trasporto.py": "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
           "collaudo.py": "4f3a327547236e80b5b5aa5d244a7363386d142ca4d3e140ef743b12cf8a3a93"}
QFILE = r"""
import json
import sys
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QCoreApplication, QFile, QIODevice
app=QCoreApplication([])
pipe=QFile(sys.argv[2])
flags=QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered
assert pipe.open(flags),pipe.errorString()
for line in sys.stdin.buffer:
    event=json.loads(line)
    if "write" in event:
        data=bytes.fromhex(event["write"])
        assert pipe.write(data)==len(data),pipe.errorString()
        assert pipe.flush(),pipe.errorString()
    else:
        expected=bytes.fromhex(event["read"])
        result=bytes(pipe.read(len(expected)))
        assert result==expected,(len(result),len(expected),pipe.errorString())
        print("ACK_OK",flush=True)
pipe.close()
"""


def run(case, directory, fixture, pipe_class, handle_class, manifest):
    from pubblica import DifferentialPublication
    from trasporto import ARMS, canonical

    address = r"\\.\pipe\BKL046-MARS-PIPE-" + uuid4().hex
    with ExitStack() as stack:
        listener = stack.enter_context(pipe_class(address))
        listener.begin_accept()
        client = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-u", "-c", QFILE, fixture["QT_RUNTIME"], address],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        stack.callback(fixture["stop_fixture"], client)
        handle = stack.enter_context(handle_class(client.pid))
        facts = handle.observe()
        wire = listener.accept(4)
        js = ROOT.parent / "BKL046-MARS-DECam-Produttore-Differenziale-20261209" / "collaudo.cjs"
        produced = json.loads(subprocess.check_output([NODE, str(js), str(facts["session"])], timeout=10))
        fixed_scope = {"operation": "fixture-operation", "request": "fixture-request", "reservation": "fixture-reservation",
                       "session": facts["session"], "nonce": "a"*32, "descriptorSha256": "b"*64}
        pins = {"original": manifest["original"]["sha256"]} | {arm: row["sha256"]
                                                                for arm, row in manifest["variants"].items()}
        invoke = {arm: "fixture-" + arm for arm in ARMS}
        info = directory.stat()
        identity = info.st_dev, info.st_ino
        expected_products = {}

        def verify_artifacts(slot, reply):
            assert slot["arm"] in expected_products
            actual = expected_products[slot["arm"]].read_bytes()
            return sha256(actual).hexdigest() == reply["artifacts"]["calibratedImage"]["sha256"]

        def guard(target):
            current = target.lstat()
            return target == directory and (current.st_dev, current.st_ino) == identity

        parent = DifferentialPublication(wire, handle, scope=fixed_scope, launch_facts=facts,
                    invocations=invoke, input_pins=pins, assert_admitted=lambda binding: binding == fixed_scope,
                    directory=directory, assert_directory=guard, verify_artifacts=verify_artifacts)

        def event(action, payload):
            client.stdin.write(canonical({action: payload.hex()}) + b"\n")
            client.stdin.flush()

        def ack(packet):
            payload = canonical(packet)
            event("read", f"{len(payload):04x}".encode("ascii") + payload)

        for sequence, (arm, text, frame) in enumerate(zip(ARMS, produced["replies"], produced["frames"], strict=True), 1):
            reply = json.loads(text)
            if case == "no-model":
                del reply["artifacts"]["model"]
                reply["evidence"]["modelReadback"] = None
                reply["evidence"]["nativeOutcome"] = "NATIVE_CAUSE_UNPROVEN"
                raw = canonical(reply)
                frame = canonical(dict(json.loads(frame), replySha256=sha256(raw).hexdigest())).decode("ascii")
            else:
                raw = text.encode("ascii")
            content_pin = sha256(raw).hexdigest()
            artifact = directory / f"stage-{sequence}-fixture-product"
            artifact.write_bytes((arm + "-calibrated.xisf").encode("ascii"))
            expected_products[arm] = artifact
            artifact_sha = reply["artifacts"]["calibratedImage"]["sha256"]
            original = directory / f"stage-{sequence}-reply.json"
            if case == "artifact-changed":
                artifact.write_bytes(b"fixture alteration")
            if case == "collision":
                original.write_bytes(b"previous attempt")
            header = canonical(dict(reply["scope"], nonce=fixed_scope["nonce"],
                              descriptorSha256=fixed_scope["descriptorSha256"], sequence=sequence,
                              requestSha256=reply["requestSha256"], byteLength=len(raw),
                              replySha256="0"*64 if case == "digest" else content_pin,
                              schema="BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1"))
            event("write", header)
            event("write", raw[:200])
            event("write", raw[200:])
            if case not in ("collision", "digest"):
                ack({"schema": "BKL046_DECAM_DIFFERENTIAL_REPLY_PUBLISHED_V1", "arm": arm, "sequence": sequence,
                     "replySha256": content_pin})
                event("write", frame.encode("ascii"))
                if case == "success" and sequence < len(ARMS):
                    ack(dict(fixed_scope, arm=arm, sequence=sequence, replySha256=content_pin,
                             nextArm=ARMS[sequence], nextSequence=sequence+1, decision="MODEL_REVIEWED"))

            def receive():
                return parent.receive_stage(arm, request_sha256=reply["requestSha256"],
                                            calibrated_sha256=artifact_sha)

            if case == "digest":
                fixture["reject"](receive, "DECAM_DIFFERENTIAL_PUBLICATION_DIGEST")
                assert not original.exists()
            elif case == "collision":
                try:
                    receive()
                except FileExistsError:
                    assert original.read_bytes() == b"previous attempt"
                else:
                    raise AssertionError("Existing reply was overwritten")
            else:
                received = receive()
                assert original.read_bytes() == raw and received["replySha256"] == content_pin
                assert received["artifactsVerified"] == (case != "artifact-changed")
                assert received["modelReviewed"] == (case == "success")
            if case != "success":
                fixture["reject"](receive, "DECAM_DIFFERENTIAL_PUBLICATION_ORDER")
                break
        client.stdin.close()
        assert client.wait(timeout=5) == 0, client.stderr.read().decode(errors="replace")
        expected = 5 if case == "success" else 1 if case in ("artifact-changed", "no-model") else 0
        assert client.stdout.read().splitlines() == [b"ACK_OK"] * expected
        return expected


def main(output, assets):
    for name, pin in SOURCES.items():
        if sha256((TRANSPORT / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Fixed parent component differs: {name}")
    sys.path.insert(0, str(TRANSPORT))
    fixture = runpy.run_path(str(TRANSPORT / "collaudo.py"))
    base = Path("O:/")
    pipe_class = fixture["load"](base / "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                                  "5e05286da8fc0c27782b04a3c18153adadbEE86e0f273ee30dd28a0598e06a2d".lower())["LocalPipe"]
    handle_class = fixture["load"](base / "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                                    "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
    data = (assets / "manifest.json").read_bytes()
    if sha256(data).hexdigest() != "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f":
        raise ValueError("Frozen experiment manifest differs")
    manifest = json.loads(data)
    cases = {}
    with TemporaryDirectory() as work:
        for case in ("success", "artifact-changed", "no-model", "collision", "digest"):
            directory = Path(work) / case
            directory.mkdir()
            cases[case] = run(case, directory, fixture, pipe_class, handle_class, manifest)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"wireAcknowledgements": cases, "nativeExecutions": 0, "admissionSimulated": True},
                  out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
