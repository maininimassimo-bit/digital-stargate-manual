"""Verify the acquired enrollment and consume each DECam action once."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat


OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
CLAIM_FIELDS = ("operation", "sessionNonce", "enrollmentSha256", "operatorGrantSha256", "subjectSha256")
LEASE_FIELDS = ("operation", "reservation", "session", "originalParentPid", "originalParentFiletime",
                "currentSha256", "r4ManifestSha256", "activeSha256", "originalSha256")
ACTIONS = ("START_NATIVE", "CLOSE_NATURAL")
HASH = re.compile("[0-9a-f]{64}")
NONCE = re.compile("[0-9a-f]{32}")
UUID = re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
FILETIME = re.compile("[1-9][0-9]{0,19}")
REPARSE = stat.FILE_ATTRIBUTE_REPARSE_POINT
LIMIT = 8192


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value, pattern):
    return type(value) is str and bool(pattern.fullmatch(value))


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row, *, sorted_keys=False):
    return json.dumps(row, sort_keys=sorted_keys, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def original_claim(claim):
    return encode({"schema": "DECAM_ORION_ENROLLMENT_CONSUMED_V1",
                   **{key: claim[key] for key in CLAIM_FIELDS}}) + b"\n"


def action_nonce(claim, action):
    return digest(encode({"action": action, **{key: claim[key] for key in (
        "sessionNonce", "operatorGrantSha256", "subjectSha256",
    )}}, sorted_keys=True))[:32]


def identity(info):
    return info.st_dev, info.st_ino, info.st_birthtime_ns


def directory_id(path):
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & REPARSE and info.st_ino != 0,
         "DECAM_CONSUME_DIRECTORY")
    return identity(info)


def directory_fence(path, expected):
    need(path.drive.upper() == "O:" and path.is_absolute() and ".." not in path.parts
         and path.resolve(strict=True) == path, "DECAM_CONSUME_DIRECTORY_SCOPE")
    chain = {node: directory_id(node) for node in (*path.parents, path)}
    need(chain[path] == tuple(expected) and len({row[0] for row in chain.values()}) == 1,
         "DECAM_CONSUME_DIRECTORY_PIN")

    def check():
        need(all(directory_id(node) == pin for node, pin in chain.items()), "DECAM_CONSUME_DIRECTORY_DRIFT")

    return check


def file_pin(info):
    need(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & REPARSE
         and info.st_nlink == 1 and 0 < info.st_size <= LIMIT, "DECAM_CONSUME_FILE_TYPE")
    return (*identity(info), info.st_size, info.st_mtime_ns)


def read_record(path):
    at_path = file_pin(path.lstat())
    with path.open("rb") as stream:
        need(file_pin(os.fstat(stream.fileno())) == at_path, "DECAM_CONSUME_OPEN_CHANGED")
        raw = stream.read(LIMIT + 1)
        need(len(raw) == at_path[-2] and file_pin(os.fstat(stream.fileno())) == at_path,
             "DECAM_CONSUME_READ_CHANGED")
    need(file_pin(path.lstat()) == at_path, "DECAM_CONSUME_PATH_CHANGED")
    return raw, at_path


class Consume:
    def __init__(self, *, enrolled, enrolled_id, actions, actions_id, claim, acquisition_sha256, read_lease):
        need(set(claim) == set(CLAIM_FIELDS) and claim["operation"] == OPERATION
             and text(claim["sessionNonce"], NONCE)
             and all(text(claim[key], HASH) for key in CLAIM_FIELDS[2:])
             and text(acquisition_sha256, HASH), "DECAM_CONSUME_ENROLLMENT_SCOPE")
        self.enrolled, self.actions = Path(enrolled), Path(actions)
        need(self.enrolled != self.actions and self.enrolled not in self.actions.parents
             and self.actions not in self.enrolled.parents, "DECAM_CONSUME_DISTINCT_ROOTS")
        self.check_enrolled = directory_fence(self.enrolled, enrolled_id)
        self.check_actions = directory_fence(self.actions, actions_id)
        self.claim = dict(claim)
        self.original = original_claim(claim)
        need(digest(self.original) == acquisition_sha256, "DECAM_CONSUME_ACQUISITION_PIN")
        self.read_lease = read_lease
        self.lease = self._lease()
        self.phase, self.failed = 0, False
        self.used = {}
        self.initial_read = self._acquire_record()

    def _lease(self):
        live = self.read_lease()
        need(set(LEASE_FIELDS) <= live.keys() and live["operation"] == OPERATION and text(live["reservation"], UUID)
             and all(type(live[key]) is int and 0 < live[key] < 2**32 for key in ("session", "originalParentPid"))
             and text(live["originalParentFiletime"], FILETIME)
             and all(text(live[key], HASH) for key in LEASE_FIELDS[5:]), "DECAM_CONSUME_LEASE_SCOPE")
        return {key: live[key] for key in LEASE_FIELDS}

    def _acquire_record(self):
        self.check_enrolled()
        raw, facts = read_record(self.enrolled / (self.claim["sessionNonce"] + ".json"))
        self.check_enrolled()
        need(raw == self.original, "DECAM_CONSUME_ACQUISITION_BYTES")
        return facts

    def _check(self):
        need(self.initial_read == self._acquire_record() and self.lease == self._lease(),
             "DECAM_CONSUME_SCOPE_DRIFT")
        self.check_actions()
        need(all(read_record(path) == record for path, record in self.used.items()),
             "DECAM_CONSUME_ACTION_DRIFT")
        self.check_actions()

    def read_claim(self):
        need(not self.failed, "DECAM_CONSUME_FENCED")
        try:
            self._check()
            return dict(self.claim)
        except Exception:
            self.failed = True
            raise

    def consume_action(self, requested):
        need(not self.failed, "DECAM_CONSUME_FENCED")
        try:
            need(self.phase < len(ACTIONS), "DECAM_CONSUME_ORDER")
            action = ACTIONS[self.phase]
            use = action_nonce(self.claim, action)
            need(type(requested) is dict and requested == {**self.claim, "sessionNonce": use},
                 "DECAM_CONSUME_REQUEST")
            self._check()
            path = self.actions / (use + ".json")
            row = {"schema": "DECAM_ORION_ACTION_CONSUMED_R4_V1", "action": action, "actionNonce": use,
                   "acquisitionSha256": digest(self.original), "claim": self.claim, "lease": self.lease}
            raw = encode(row, sorted_keys=True) + b"\n"
            try:
                stream = path.open("xb")
            except FileExistsError as error:
                raise ValueError("DECAM_CONSUME_ALREADY_RESERVED") from error
            with stream:
                identity_at_open = identity(os.fstat(stream.fileno()))
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                facts = file_pin(os.fstat(stream.fileno()))
                need(facts[:3] == identity_at_open, "DECAM_CONSUME_HANDLE_CHANGED")
            need(read_record(path) == (raw, facts), "DECAM_CONSUME_WRITE_READBACK")
            self.used[path] = (raw, facts)
            self._check()
            self.phase += 1
            return {"sessionNonce": use, "recordSha256": digest(raw)}
        except Exception:
            self.failed = True
            raise
