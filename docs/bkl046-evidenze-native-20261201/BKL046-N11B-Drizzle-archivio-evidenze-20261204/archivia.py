"""Publish create-only N11B capture and terminal evidence on Windows."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import UUID
from zipfile import ZIP_STORED, ZipFile, ZipInfo


PIN = re.compile(r"[a-f0-9]{64}")


def need(ok, code):
    if not ok:
        raise ValueError(code)


def digest(value):
    return sha256(value).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def packet(files):
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_STORED) as archive:
        for name, content in sorted(files.items()):
            archive.writestr(ZipInfo(name), content)
    return stream.getvalue()


def atomic_new(target, raw, verify):
    """Flush staging bytes, then publish by Windows same-directory no-replace rename."""
    need(os.name == "nt", "N11B_ARCHIVE_WINDOWS_REQUIRED")
    fd, staging_path = tempfile.mkstemp(prefix=".n11b-", suffix=".tmp", dir=target.parent)
    staging = Path(staging_path)
    renamed = False
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        need(staging.read_bytes() == raw, "N11B_ARCHIVE_STAGING_READBACK")
        verify()
        os.rename(staging, target)
        renamed = True
        need(target.read_bytes() == raw, "N11B_ARCHIVE_PUBLISHED_READBACK")
        verify()
    finally:
        if not renamed:
            staging.unlink(missing_ok=True)
    return digest(raw)


class Archive:
    def __init__(self, directory, reservation, verify):
        need(str(UUID(reservation)) == reservation and UUID(reservation).version == 4,
             "N11B_ARCHIVE_RESERVATION")
        need(directory.is_absolute() and directory.resolve(strict=True) == directory and directory.is_dir(),
             "N11B_ARCHIVE_DIRECTORY")
        self.directory = directory
        self.reservation = reservation
        self.verify = verify
        self.capture = None

    def persist_capture(self, pre_pin, proof, text, frame, receipt, log, seal):
        need(self.capture is None and type(pre_pin) is str and PIN.fullmatch(pre_pin) is not None
             and proof["reservation"] == self.reservation, "N11B_ARCHIVE_CAPTURE_SCOPE")
        text = text.encode("utf-8")
        log_proof = proof["pjsrLog"]
        need(proof["receiptSha256"] == digest(receipt) == log_proof["receiptSha256"]
             and proof["consoleSha256"] == digest(text) and proof["frameSha256"] == digest(frame)
             and log_proof["transcriptSha256"] == digest(log) and log_proof["sealSha256"] == digest(seal)
             and log_proof["transcriptBytes"] == len(log), "N11B_ARCHIVE_CAPTURE_DIGEST")
        files = {"frame.bmp": frame, "console.txt": text, "receipt.json": receipt,
                 "console.bin": log, "console-evidence.json": seal, "proof.json": canonical(proof)}
        manifest = {"schema": "BKL046_N11B_CAPTURE_ARCHIVE_V1", "reservation": self.reservation,
                    "precloseSha256": pre_pin,
                    "files": {name: {"sha256": digest(raw), "bytes": len(raw)} for name, raw in files.items()}}
        raw = packet(dict(files, **{"manifest.json": canonical(manifest)}))
        target = self.directory / f"{self.reservation}-capture.zip"
        stamp = atomic_new(target, raw, self.verify)
        self.capture = (stamp, len(raw), pre_pin, digest(receipt), log_proof.copy())

    def persist_terminal(self, closed):
        need(self.capture is not None, "N11B_ARCHIVE_CAPTURE_REQUIRED")
        stamp, size, pre_pin, receipt_pin, log_proof = self.capture
        need(closed["reservation"] == self.reservation and closed["precloseSha256"] == pre_pin
             and closed["receiptSha256"] == receipt_pin and closed["pjsrLog"] == log_proof
             and closed["sameOriginalExitedZero"] is True
             and closed["normalCommonReleaseAuthorized"] is False, "N11B_ARCHIVE_TERMINAL_SCOPE")
        capture = self.directory / f"{self.reservation}-capture.zip"
        target = self.directory / f"{self.reservation}-terminal.json"

        def verify_capture():
            self.verify()
            need(capture.stat().st_size == size and digest(capture.read_bytes()) == stamp,
                 "N11B_ARCHIVE_CAPTURE_ALTERED")

        envelope = {"schema": "BKL046_N11B_TERMINAL_ARCHIVE_V1", "captureSha256": stamp,
                    "captureBytes": size, "terminal": closed}
        return atomic_new(target, canonical(envelope), verify_capture)
