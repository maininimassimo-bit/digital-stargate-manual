"""Verify the service close proposal with real Windows process handles."""

from base64 import b64decode
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "chiusura.py"))
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+6nxkAAAAASUVORK5CYII=")
RESERVATION = "00000000-0000-4000-8000-000000000033"


def canonical(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def fixture(directory, scope, process, image_sha, start):
    stage_rows = []
    for sequence, arm in enumerate(("original", "gradientOnly", "gradientAndSources"), 1):
        request = canonical({"stage": sequence, "arm": arm, "kind": "request"})
        reply = canonical({"stage": sequence, "arm": arm, "kind": "reply"})
        (directory / f"stage-{sequence}-request.json").write_bytes(request)
        (directory / f"stage-{sequence}-reply.json").write_bytes(reply)
        stage_rows.append({"arm": arm, "sequence": sequence, "requestSha256": digest(request),
                           "replySha256": digest(reply), "frameSha256": "e" * 64, "outcome": "MODEL_READ_BACK"})
    context = {key: scope[key] for key in ("operation", "reservation", "session", "request", "nonce", "descriptorSha256")}
    terminal = canonical({"schema": "BKL046_DECAM_DIFFERENTIAL_TERMINAL_V1", **context,
                          "slot": 221, "bindingSha256": start["bindingSha256"],
                          "stages": stage_rows, "outcome": "MODEL_READ_BACK"})
    (directory / "decam-terminal.json").write_bytes(terminal)
    (directory / "decam-terminal-frame.png").write_bytes(PNG)
    proposed = {"schema": "BKL046_DECAM_CLOSE_PREPARED_V1", "action": "CLOSE_NATURAL", **context, "slot": 221,
                "bindingSha256": start["bindingSha256"], "terminalSha256": digest(terminal), "frameSha256": digest(PNG),
                "pid": process["pid"], "hwnd": 12345, "creationFiletime": process["creationFiletime"],
                "originalParentPid": scope["originalParentPid"], "imageSha256": image_sha,
                "frameBytes": len(PNG), "terminalBytes": len(terminal)}
    (directory / "decam-close-prepared.json").write_bytes(canonical(proposed))
    return proposed


def exercise():
    source = API["read_code"](API["IDENTITY"], API["IDENTITY_SHA"])
    info = {"__name__": "pinned_test_process", "__file__": str(API["IDENTITY"])}
    exec(compile(source, str(API["IDENTITY"]), "exec"), info)
    image = Path(sys.executable)
    with image.open("rb") as stream:
        image_sha = file_digest(stream, "sha256").hexdigest()
    with info["LiveProcess"](os.getpid()) as me:
        parent = me.observe()
    with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                          stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            with info["LiveProcess"](child.pid) as peer:
                original = peer.observe()
            lease = {"operation": OPERATION, "reservation": RESERVATION, "session": parent["session"],
                     "originalParentPid": parent["pid"], "originalParentFiletime": parent["creationFiletime"],
                     "currentSha256": "a" * 64, "r4ManifestSha256": "b" * 64, "activeSha256": "c" * 64,
                     "originalSha256": "d" * 64}
            scope = {**{key: lease[key] for key in ("operation", "reservation", "session", "originalParentPid")},
                     "slot": 221, "request": "fixture-orion", "nonce": "1" * 32, "descriptorSha256": "f" * 64}
            start = {**{key: scope[key] for key in ("operation", "reservation", "session", "slot")},
                     "action": "START_NATIVE", "bindingSha256": "3" * 64, "entrySha256": "4" * 64}
            with TemporaryDirectory(prefix="decam-close-candidate-", dir="O:/") as work, ExitStack() as stack:
                root = Path(work)
                directory = root / RESERVATION
                directory.mkdir()
                proposed = fixture(directory, scope, original, image_sha, start)
                observer = API["process_reader"](stack, image, image_sha)

                def create():
                    return API["CloseReader"](scope=scope, read_lease=lambda: dict(lease), image_sha256=image_sha,
                                              root=root, observe_process=observer)

                def ready(request=start):
                    reader = create()
                    reader.observe_issued(request, canonical({"body": request, "signature": "fixture"}))
                    reader.confirm("START_NATIVE")
                    return reader

                missing = create()
                refuse(missing.read, "DECAM_CLOSE_OPERATIVE_START_UNCONFIRMED")
                refuse(missing.read, "DECAM_CLOSE_OPERATIVE_FENCED")
                wrong = ready({**start, "bindingSha256": "5" * 64})
                refuse(wrong.read, "DECAM_CLOSE_OBS_TERMINAL")
                reader = ready()
                assert reader.read() == proposed and reader.read() == proposed
                assert not API["FLAGS"].intersection(proposed)
                changed = directory / "stage-2-reply.json"
                raw = changed.read_bytes()
                changed.write_bytes(raw + b"\n")
                refuse(reader.read, "DECAM_CLOSE_OBS_STAGE_DRIFT")
                changed.write_bytes(raw)
                refuse(reader.read, "DECAM_CLOSE_OPERATIVE_FENCED")
                dead = ready()
                assert dead.read() == proposed
                child.stdin.close()
                assert child.wait(timeout=5) == 0
                refuse(dead.read, "MARS_PROCESS_NOT_LIVE")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


def main():
    exercise()
    service = runpy.run_path(str(ROOT / "ingresso.py"))
    refuse(lambda: service["serve"](
        configuration={}, observer={}, usage=dict.fromkeys(("enrolled", "enrolled_id", "actions", "actions_id")),
        acquisition_sha256="", fd3={}, caller_pid=0, caller_filetime="", image_path_sha256="b" * 64,
        bridge={}, operator_sid="", scope={}, enrollment_nonce="", expires_ms=0, ready=None, confirmed=None,
    ), "DECAM_OPERATOR_TOKEN_SCOPE")
    print(json.dumps({"separateOriginalProcessAndParentRead": True, "windowTicketIsNotAnAuthorization": True,
                      "absentStartAckRejected": True, "wrongStartBindingRejected": True,
                      "changedStageAndExitedProcessRejected": True, "ordinaryServiceEntryRefused": True,
                      "actualGraphicProofUsedInThisTest": False, "canonicalAdmissionRequested": False,
                      "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
