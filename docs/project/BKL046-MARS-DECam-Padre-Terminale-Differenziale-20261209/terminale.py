"""Seal the differential stage bindings for one ordinary close decision."""

from hashlib import sha256
import os
from pathlib import Path
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISREG

from pubblica import decode
from trasporto import ARMS, HEX, SCHEMA as FRAME_SCHEMA, SCOPE, canonical, require


OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
SCHEMA = "BKL046_DECAM_DIFFERENTIAL_TERMINAL_V1"


def digest(raw):
    return sha256(raw).hexdigest()


def stable(path, limit):
    def identity(stat):
        require(S_ISREG(stat.st_mode) and not stat.st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT
                and stat.st_nlink == 1 and 0 < stat.st_size <= limit, "DECAM_TERMINAL_FILE")
        return (stat.st_dev, stat.st_ino, stat.st_birthtime_ns, stat.st_mtime_ns, stat.st_size)
    before = identity(path.lstat())
    with path.open("rb") as stream:
        require(identity(os.fstat(stream.fileno())) == before, "DECAM_TERMINAL_FILE_DRIFT")
        raw = stream.read(limit+1)
        require(len(raw) == before[-1] and identity(os.fstat(stream.fileno())) == before,
                "DECAM_TERMINAL_FILE_DRIFT")
    require(identity(path.lstat()) == before, "DECAM_TERMINAL_FILE_DRIFT")
    return raw, before


class DifferentialTerminal:
    def __init__(self, directory, scope, invocations, binding_sha256, *, assert_live, assert_artifacts, open_locks):
        self._scope = dict(scope)
        self._invocations = dict(invocations)
        self._binding = binding_sha256
        self._directory = Path(directory)
        require(set(scope) == SCOPE and scope["operation"] == OPERATION and set(invocations) == set(ARMS)
                and self._directory.is_absolute() and self._directory.drive.upper() == "O:"
                and self._directory.name == scope["reservation"] and HEX.fullmatch(binding_sha256),
                "DECAM_TERMINAL_SCOPE")
        self._live, self._artifacts, self._open = assert_live, assert_artifacts, open_locks
        self._stage_files = {}
        self._receipt = None
        self._locks = None
        self._attempted = False

    def _guard(self):
        require(self._live() is True and self._directory.resolve(strict=True) == self._directory,
                "DECAM_TERMINAL_ADMISSION")

    def seal(self, results, request_digests):
        require(not self._attempted, "DECAM_TERMINAL_ALREADY_ATTEMPTED")
        self._attempted = True
        self._guard()
        require(0 < len(results) <= len(ARMS) and set(request_digests) == set(ARMS[:len(results)])
                and [row["arm"] for row in results] == list(ARMS[:len(results)])
                and all(row["modelReviewed"] is True for row in results[:-1])
                and (len(results) == len(ARMS) or results[-1]["modelReviewed"] is False),
                "DECAM_TERMINAL_STAGE_ORDER")
        stages = []
        for sequence, row in enumerate(results, 1):
            arm = row["arm"]
            require(type(row["sequence"]) is int and sequence == row["sequence"]
                    and type(row["modelReviewed"]) is bool and type(row["artifactsVerified"]) is bool
                    and (not row["modelReviewed"] or row["artifactsVerified"])
                    and all(type(value) is str and HEX.fullmatch(value) for value in (
                        request_digests[arm], row["replySha256"], row["frameSha256"])),
                    "DECAM_TERMINAL_AUTHENTICATED_STAGE")
            req_path = self._directory / f"stage-{sequence}-request.json"
            reply_path = self._directory / f"stage-{sequence}-reply.json"
            req, original = stable(req_path, 65536), stable(reply_path, 65536)
            reply = decode(original[0])
            stage_scope = {key: self._scope[key] for key in ("operation", "reservation", "session", "request")}
            slot = dict(stage_scope, arm=arm, field="Orion", invocation=self._invocations[arm])
            expected_request = dict(schema="BKL046_DECAM_DIFFERENTIAL_REQUEST_V1", scope=slot, sequence=sequence,
                                    nonce=self._scope["nonce"], descriptorSha256=self._scope["descriptorSha256"])
            outcome = "MODEL_READ_BACK" if row["modelReviewed"] else "NATIVE_CAUSE_UNPROVEN"
            input_sha = reply["evidence"]["formatReadback"]["inputFitsSha256"]
            calibrated_sha = reply["artifacts"]["calibratedImage"]["sha256"]
            require(all(type(value) is str and HEX.fullmatch(value) for value in (input_sha, calibrated_sha)),
                    "DECAM_TERMINAL_FRAME_INPUT")
            frame = canonical(dict(self._scope, schema=FRAME_SCHEMA, field="Orion", arm=arm,
                                  invocation=self._invocations[arm], sequence=sequence,
                                  inputFitsSha256=input_sha, calibratedSha256=calibrated_sha,
                                  replySha256=row["replySha256"]))
            require(req[0] == canonical(expected_request) and digest(req[0]) == request_digests[arm]
                    and digest(original[0]) == row["replySha256"] and reply["scope"] == slot
                    and digest(frame) == row["frameSha256"] and reply["schema"] == "BKL046_DECAM_DIFFERENTIAL_REPLY_V1"
                    and reply["sequence"] == sequence and reply["requestSha256"] == digest(req[0])
                    and reply["nonce"] == self._scope["nonce"]
                    and reply["descriptorSha256"] == self._scope["descriptorSha256"]
                    and reply["evidence"]["nativeOutcome"] == outcome, "DECAM_TERMINAL_STAGE_BINDING")
            self._stage_files.update({req_path:req, reply_path:original})
            stages.append(dict(arm=arm, sequence=sequence, requestSha256=request_digests[arm],
                               replySha256=row["replySha256"], frameSha256=row["frameSha256"], outcome=outcome))
        require(self._artifacts() is True, "DECAM_TERMINAL_ARTIFACT_CUSTODY")
        report = dict(schema=SCHEMA, **self._scope, slot=221, bindingSha256=self._binding,
                      stages=stages, outcome=stages[-1]["outcome"])
        raw = canonical(report)
        leaf = self._directory / "decam-terminal.json"
        with leaf.open("xb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        self._receipt = stable(leaf, 16384)
        require(self._receipt[0] == raw, "DECAM_TERMINAL_RECEIPT_DRIFT")
        self._locks = self._open([
            dict(path=path.as_posix(), byteLength=len(held[0]), sha256=digest(held[0]))
            for path, held in {**self._stage_files, leaf:self._receipt}.items()
        ], guard=self._guard)
        return self.observe()

    def observe(self):
        self._guard()
        require(self._locks is not None, "DECAM_TERMINAL_UNSEALED")
        self._locks.verify()
        require(self._artifacts() is True
                and all(stable(path, 65536) == expected for path, expected in self._stage_files.items())
                and stable(self._directory / "decam-terminal.json", 16384) == self._receipt,
                "DECAM_TERMINAL_RECEIPT_DRIFT")
        return dict(observed=decode(self._receipt[0]), receiptSha256=digest(self._receipt[0]))

    def release(self, confirm_exit):
        require(confirm_exit() is True, "DECAM_TERMINAL_EXIT_UNPROVEN")
        if self._locks is not None:
            self._locks.release()
            self._locks = None
