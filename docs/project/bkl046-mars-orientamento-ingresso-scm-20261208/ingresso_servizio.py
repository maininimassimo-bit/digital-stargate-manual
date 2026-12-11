"""Bind a service request to the exact live R4 attempt before using the vault."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import os
import re

from conferma import PIN, require, wire
from fonte_r4 import ProcessWitness, ReadAuthority, from_pairs, identity, open_record, record_identity
from verifica import OPERATION

NONCE = re.compile(r"[a-f0-9]{32}")
ADDRESS = re.compile(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}")
LOGON = re.compile(r"S-1-5-5-[0-9]+-[0-9]+")
FIELDS = {"schema", "handoff", "parentCreation", "observer", "observerAddress", "issuerAddress",
          "subjectSha256", "grantSha256", "logonSid"}
HANDOFF = {"schema", "admission", "guardianPid", "guardianCreationFiletime", "guardianSession",
           "callerPid", "recordPins", "registryDirectoryIdentity", "workRoot", "sessionNonce", "claimSha256"}
ADMISSION = {"operation", "reservation", "session", "originalParentPid", "activeSha256", "originalSha256"}
SERVICE_SCHEMA = "ZTF_ORIENTATION_SERVICE_REQUEST_V1"


def _matches(regex, value):
    return isinstance(value, str) and regex.fullmatch(value) is not None


@contextmanager
def bind_request(raw, *, state, work_base, subject_sha256, grant_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= 8192, "ZTF_ISSUER_REQUEST_SIZE")
    row = json.loads(raw, object_pairs_hook=from_pairs)
    require(type(row) is dict and set(row) == FIELDS and wire(row) == raw and
            row["schema"] == SERVICE_SCHEMA and _matches(PIN, subject_sha256) and
            _matches(PIN, grant_sha256) and row["subjectSha256"] == subject_sha256 and
            row["grantSha256"] == grant_sha256, "ZTF_ISSUER_REQUEST_SCOPE")
    handoff = row["handoff"]
    require(type(handoff) is dict and set(handoff) == HANDOFF and
            handoff["schema"] == "ZTF_R4_PARENT_HANDOFF_V1" and
            _matches(NONCE, handoff["sessionNonce"]) and _matches(PIN, handoff["claimSha256"]),
            "ZTF_ISSUER_REQUEST_HANDOFF")
    admitted = handoff["admission"]
    require(type(admitted) is dict and set(admitted) == ADMISSION and admitted["operation"] == OPERATION and
            type(admitted["session"]) is int and admitted["session"] > 0 and
            isinstance(admitted["reservation"], str), "ZTF_ISSUER_REQUEST_ADMISSION")
    observer = row["observer"]
    require(type(observer) is dict and set(observer) == {"pid", "creation", "session"} and
            observer["session"] == admitted["session"] and
            observer["pid"] not in (admitted["originalParentPid"],handoff["guardianPid"],handoff["callerPid"]) and
            _matches(ADDRESS, row["observerAddress"]) and _matches(ADDRESS, row["issuerAddress"]) and
            row["observerAddress"] != row["issuerAddress"] and _matches(LOGON, row["logonSid"]),
            "ZTF_ISSUER_REQUEST_OBSERVER")
    directory = Path(handoff["workRoot"])
    require(directory == Path(work_base) / admitted["reservation"] and
            directory.resolve(strict=True) == directory, "ZTF_ISSUER_REQUEST_WORK")
    identity(directory, directory=True)
    require(_matches(re.compile(r"[1-9][0-9]{0,19}"), handoff["guardianCreationFiletime"]),
            "ZTF_ISSUER_REQUEST_GUARDIAN")
    with ExitStack() as stack:
        def witness(pid, creation, session):
            result = ProcessWitness(pid, creation, session)
            stack.callback(result.close)
            return result
        parent = witness(admitted["originalParentPid"], row["parentCreation"], admitted["session"])
        guardian = witness(handoff["guardianPid"], int(handoff["guardianCreationFiletime"]), handoff["guardianSession"])
        observed = witness(**observer)
        authority = ReadAuthority(Path(state), directory_id=tuple(handoff["registryDirectoryIdentity"]),
                                  reservation=admitted["reservation"], original=parent, guardian=guardian,
                                  caller_pid=handoff["callerPid"], record_pins=handoff["recordPins"], operation=OPERATION)
        require(authority.read() == admitted, "ZTF_ISSUER_REQUEST_RECORDS")
        claim = dict(action="ACQUIRE", sessionNonce=handoff["sessionNonce"], claimSha256=handoff["claimSha256"])
        yield authority, admitted, claim, observed, row


def consume_once(directory, directory_identity, *, raw, admitted, claim, grant_sha256):
    """Persist the attempt before serving any permits. An incomplete record still consumes it."""
    directory = Path(directory)
    require(directory.is_absolute() and directory.resolve(strict=True) == directory and
            identity(directory, directory=True) == directory_identity and
            _matches(NONCE, claim["sessionNonce"]) and _matches(PIN, grant_sha256),
            "ZTF_ISSUER_CONSUMPTION_SCOPE")
    path = directory / (claim["sessionNonce"] + ".json")
    body = wire(dict(schema="ZTF_ISSUER_ATTEMPT_CONSUMED_V1", operation=OPERATION,
                     requestSha256=sha256(raw).hexdigest(), reservation=admitted["reservation"],
                     grantSha256=grant_sha256, claimSha256=claim["claimSha256"]))
    try:
        with path.open("xb") as stream:
            require(stream.write(body) == len(body), "ZTF_ISSUER_CONSUMPTION_WRITE")
            stream.flush()
            os.fsync(stream.fileno())
            expected = record_identity(os.fstat(stream.fileno()))
    except FileExistsError as exc:
        raise ValueError("ZTF_ISSUER_ATTEMPT_ALREADY_CONSUMED") from exc
    with open_record(path) as stream:
        require(stream.read(len(body)+1) == body and
                record_identity(os.fstat(stream.fileno())) == expected == identity(path) and
                identity(directory, directory=True) == directory_identity,
                "ZTF_ISSUER_CONSUMPTION_READBACK")
