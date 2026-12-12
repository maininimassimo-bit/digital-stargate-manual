from contextlib import contextmanager
import json
from pathlib import Path
import runpy
import sys
import tempfile
from uuid import uuid4
from zipfile import ZipFile


MODULE = runpy.run_path(str(Path(__file__).with_name("archivia.py")))
Archive = MODULE["Archive"]
digest = MODULE["digest"]


@contextmanager
def rejected(kind, message=None):
    try:
        yield
    except kind as error:
        if message is not None and str(error) != message:
            raise
    else:
        raise AssertionError("Expected refusal")


def main():
    report = Path(sys.argv[1])
    reservation = str(uuid4())
    text = "fixture window snapshot text"
    frame, receipt, log, seal = b"fixture frame", b"fixture receipt", b"fixture log", b"fixture seal"
    pre_pin, receipt_pin = "b" * 64, digest(receipt)
    transcript = dict(receiptSha256=receipt_pin, transcriptSha256=digest(log), sealSha256=digest(seal),
                      transcriptBytes=len(log))
    proof = dict(reservation=reservation, receiptSha256=receipt_pin, consoleSha256=digest(text.encode()),
                 frameSha256=digest(frame), pjsrLog=transcript)
    closed = dict(reservation=reservation, precloseSha256=pre_pin, receiptSha256=receipt_pin,
                  pjsrLog=transcript, sameOriginalExitedZero=True, normalCommonReleaseAuthorized=False)
    steps = []
    with tempfile.TemporaryDirectory(prefix="replica-", dir=report.parent) as scratch:
        directory = Path(scratch).resolve(strict=True)
        archive = Archive(directory, reservation, lambda: steps.append("checked"))
        capture = directory / f"{reservation}-capture.zip"
        terminal = directory / f"{reservation}-terminal.json"
        with rejected(ValueError, "N11B_ARCHIVE_CAPTURE_REQUIRED"):
            archive.persist_terminal(closed)
        with rejected(ValueError, "N11B_ARCHIVE_CAPTURE_DIGEST"):
            archive.persist_capture(pre_pin, proof, text, frame, receipt, log + b"x", seal)
        assert not capture.exists()
        archive.persist_capture(pre_pin, proof, text, frame, receipt, log, seal)
        captured = capture.read_bytes()
        with ZipFile(capture) as reader:
            manifest = json.loads(reader.read("manifest.json"))
            for name, descriptor in manifest["files"].items():
                item = reader.read(name)
                assert descriptor == {"sha256": digest(item), "bytes": len(item)}
        contender = Archive(directory, reservation, lambda: None)
        with rejected(FileExistsError):
            contender.persist_capture(pre_pin, proof, text, frame, receipt, log, seal)
        assert capture.read_bytes() == captured
        with rejected(ValueError, "N11B_ARCHIVE_TERMINAL_SCOPE"):
            archive.persist_terminal(dict(closed, receiptSha256="a" * 64))
        capture.write_bytes(captured + b" ")
        with rejected(ValueError, "N11B_ARCHIVE_CAPTURE_ALTERED"):
            archive.persist_terminal(closed)
        assert not terminal.exists()
        capture.write_bytes(captured)
        stamp = archive.persist_terminal(closed)
        final = terminal.read_bytes()
        envelope = json.loads(final)
        assert digest(final) == stamp and envelope["captureSha256"] == digest(captured)
        assert envelope["terminal"] == closed and len(steps) >= 4
        with rejected(FileExistsError):
            archive.persist_terminal(closed)
        fault = directory / "fault-record"
        calls = 0

        def gate_changed_after_publish():
            nonlocal calls
            calls += 1
            if calls == 2:
                raise ValueError("fixture changed after rename")

        with rejected(ValueError, "fixture changed after rename"):
            MODULE["atomic_new"](fault, b"immutable recovery witness", gate_changed_after_publish)
        assert fault.read_bytes() == b"immutable recovery witness"
        assert terminal.read_bytes() == final and not list(directory.glob(".n11b-*"))
    result = dict(schema="BKL046_N11B_ARCHIVE_FILE_TRANSPORT_REPLICA_V1", archiveOnMappedH=True,
                  captureMemberHashesVerified=True, captureCollisionRejected=True, terminalCollisionRejected=True,
                  prematureTerminalRejected=True, alteredCaptureRejected=True, foreignTerminalRejected=True,
                  postPublishUncertaintyPreserved=True, temporaryFilesCleared=True,
                  canonicalAdmission=False, nativePixInsightExecuted=False)
    with report.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
