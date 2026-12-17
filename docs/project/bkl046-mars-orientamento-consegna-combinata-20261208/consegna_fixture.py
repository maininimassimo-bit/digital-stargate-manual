"""Read and publish the hashed, one-shot handoff of the isolated SCM/Qt attempt."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from conferma import require, wire
from fonte_r4 import from_pairs, identity, open_record, record_identity

NONCE = re.compile(r"[a-f0-9]{24}")
PIN = re.compile(r"[a-f0-9]{64}")
MODES = {"signed", "signedWindowAltered", "changedFrame"}
MAXIMUM = 65536


def replica_root(nonce):
    require(type(nonce) is str and NONCE.fullmatch(nonce), "ZTF_QT_HANDOFF_NONCE")
    return Path(f"O:/BKL046-R3-QtReplica-{nonce}")


def directory(path, expected):
    require(path.is_absolute() and path.resolve(strict=True) == path and
            identity(path, directory=True) == tuple(expected), "ZTF_QT_HANDOFF_DIRECTORY")


def serialize(nonce, mode, request):
    require(mode in MODES and type(request) is dict, "ZTF_QT_HANDOFF_MODE")
    require(Path(request["state"]) == replica_root(nonce) / "state", "ZTF_QT_HANDOFF_STATE")
    raw = wire(dict(schema="ZTF_R3_QT_SCM_HANDOFF_V1", nonce=nonce, mode=mode, request=request))
    require(0 < len(raw) <= MAXIMUM, "ZTF_QT_HANDOFF_LENGTH")
    return raw


def decode(raw, nonce, expected_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= MAXIMUM and
            type(expected_sha256) is str and PIN.fullmatch(expected_sha256) and
            sha256(raw).hexdigest() == expected_sha256, "ZTF_QT_HANDOFF_PIN")
    data = json.loads(raw, object_pairs_hook=from_pairs)
    require(type(data) is dict and data.keys() == {"schema", "nonce", "mode", "request"} and
            data["schema"] == "ZTF_R3_QT_SCM_HANDOFF_V1" and data["nonce"] == nonce and
            serialize(nonce, data["mode"], data["request"]) == raw, "ZTF_QT_HANDOFF_ENVELOPE")
    return data


def load_held(path, directory_id, limit=MAXIMUM):
    directory(path.parent, directory_id)
    previous = identity(path)
    with open_record(path) as stream:
        raw = stream.read(limit + 1)
        require(0 < len(raw) <= limit and
                record_identity(os.fstat(stream.fileno())) == identity(path) == previous,
                "ZTF_QT_HANDOFF_FILE_DRIFT")
        directory(path.parent, directory_id)
        return raw


def write_once(path, directory_id, raw):
    """NTFS rename creates the final name only after the bytes have been flushed."""
    require(os.name == "nt" and type(raw) is bytes and 0 < len(raw) <= MAXIMUM, "ZTF_QT_HANDOFF_BYTES")
    directory(path.parent, directory_id)
    temporary = path.with_name("." + uuid4().hex + ".partial")
    owned = None
    try:
        with temporary.open("xb") as file:
            require(file.write(raw) == len(raw), "ZTF_QT_HANDOFF_WRITE")
            file.flush()
            os.fsync(file.fileno())
            owned = record_identity(os.fstat(file.fileno()))
        directory(path.parent, directory_id)
        require(owned == identity(temporary), "ZTF_QT_HANDOFF_FILE_DRIFT")
        try:
            os.rename(temporary, path)  # On Windows it fails if the destination already exists.
        except FileExistsError as error:
            raise ValueError("ZTF_QT_HANDOFF_EXISTS") from error
        owned = None
        require(load_held(path, directory_id) == raw, "ZTF_QT_HANDOFF_READBACK")
        return sha256(raw).hexdigest()
    finally:
        if owned is not None and identity(path.parent, directory=True) == tuple(directory_id):
            if identity(temporary) == owned:
                temporary.unlink()


def publish(nonce, mode, request, pending_identity):
    return write_once(replica_root(nonce) / "pending" / "request.json", pending_identity,
                      serialize(nonce, mode, request))


def read(nonce, expected_sha256, pending_identity):
    path = replica_root(nonce) / "pending" / "request.json"
    return decode(load_held(path, pending_identity), nonce, expected_sha256)
