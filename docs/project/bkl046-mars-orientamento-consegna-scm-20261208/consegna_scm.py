"""Publish an orientation service request once, under the authenticated enrollment."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import os

from conferma import PIN, PIPE_PREFIX, require, wire
from fonte_r4 import from_pairs, identity, open_record, record_identity
from ingresso_servizio import NONCE, LOGON, SERVICE_SCHEMA
from verifica import OPERATION


def enrollment_nonce(configuration):
    """Call only after the actual orientation verifier has checked the signed bundle."""
    enrollment = json.loads(b64decode(configuration["enrollmentRaw"], validate=True), object_pairs_hook=from_pairs)
    grant = json.loads(b64decode(configuration["ownerRaw"], validate=True), object_pairs_hook=from_pairs)
    nonce = enrollment["body"]["sessionNonce"]
    require(isinstance(nonce, str) and NONCE.fullmatch(nonce) and grant["body"]["sessionNonce"] == nonce,
            "ZTF_SERVICE_DELIVERY_NONCE")
    return nonce


def service_endpoints(launch_nonce):
    require(isinstance(launch_nonce, str) and NONCE.fullmatch(launch_nonce), "ZTF_SERVICE_DELIVERY_LAUNCH_NONCE")
    return tuple(PIPE_PREFIX + sha256(("BKL046-ZTF-ORIENTATION-" + role + ":" + launch_nonce).encode("ascii"))
                 .hexdigest()[:32] for role in ("ISSUER", "OBSERVER"))


def assemble_request(authority, handoff, configuration, observer, launch_nonce, logon_sid):
    admitted = authority.read()
    nonce = enrollment_nonce(configuration)
    issuer_address, observer_address = service_endpoints(launch_nonce)
    observer.check()
    require(admitted == handoff["admission"] and admitted["operation"] == OPERATION and
            nonce == handoff["sessionNonce"] and PIN.fullmatch(handoff["claimSha256"]) and
            PIN.fullmatch(configuration["subjectSha256"]) and LOGON.fullmatch(logon_sid) and
            authority.original.pid == admitted["originalParentPid"] and observer.session == admitted["session"] and
            observer.pid not in (authority.original.pid, handoff["guardianPid"], handoff["callerPid"]),
            "ZTF_SERVICE_DELIVERY_SCOPE")
    request = dict(schema=SERVICE_SCHEMA, handoff=handoff, parentCreation=authority.original.creation,
                   observer=dict(pid=observer.pid, creation=observer.creation, session=observer.session),
                   observerAddress=observer_address, issuerAddress=issuer_address,
                   subjectSha256=configuration["subjectSha256"],
                   grantSha256=sha256(b64decode(configuration["ownerRaw"], validate=True)).hexdigest(),
                   logonSid=logon_sid)
    raw = wire(request)
    require(0 < len(raw) <= 8192, "ZTF_SERVICE_DELIVERY_SIZE")
    return raw


def publish_pending(directory, directory_id, *, authority, handoff, configuration,
                    observer, launch_nonce, logon_sid, preflight):
    directory = Path(directory)
    require(directory.is_absolute() and directory.name == "pending" and
            directory.resolve(strict=True) == directory and identity(directory, directory=True) == directory_id and
            preflight() is True, "ZTF_SERVICE_DELIVERY_DIRECTORY")
    raw = assemble_request(authority, handoff, configuration, observer, launch_nonce, logon_sid)
    target = directory / (enrollment_nonce(configuration) + ".json")
    try:
        with target.open("xb") as file:
            require(file.write(raw) == len(raw), "ZTF_SERVICE_DELIVERY_WRITE")
            file.flush()
            os.fsync(file.fileno())
            written = record_identity(os.fstat(file.fileno()))
    except FileExistsError as exc:
        raise ValueError("ZTF_SERVICE_DELIVERY_EXISTS") from exc
    with open_record(target) as file:
        require(file.read(len(raw)+1) == raw and written == record_identity(os.fstat(file.fileno())) == identity(target) and
                identity(directory, directory=True) == directory_id and preflight() is True and
                authority.read() == handoff["admission"], "ZTF_SERVICE_DELIVERY_READBACK")
    return sha256(raw).hexdigest()


def read_pending(configuration, directory, read_bytes):
    path = Path(directory)
    require(path.is_absolute() and path.name == "pending", "ZTF_SERVICE_DELIVERY_DIRECTORY")
    return read_bytes(path / (enrollment_nonce(configuration) + ".json"))
