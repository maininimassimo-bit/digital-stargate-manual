"""Run the reviewed orientation issuer inside a fixture-only restricted SCM service."""
from base64 import b64decode
from contextlib import ExitStack, contextmanager
import csv
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess

from conferma import PIPE_PREFIX, require
from emittente_sonda import _pinned, _serve, issuer_bridge
from dispatcher_sonda import RunningAuthority
from fonte_r4 import ProcessWitness, ReadAuthority, kernel
from permessi_processo_sonda import permit_process_observation
from pipe_locale import LocalPipe
from sicurezza_canale_sonda import endpoint_attributes
from vault_dpapi import primitives, utc_ms
from vault_sonda import bind_vault
from verifica import OPERATION

LAB = Path("C:/Program Files/DSG-MARS-ZTF-R3-Lab")
NONCE = re.compile(r"[a-f0-9]{24}")
PIN = re.compile(r"[a-f0-9]{64}")
LOGON = re.compile(r"S-1-5-5-[0-9]{1,10}-[0-9]{1,10}")
BRIDGE_SHA = "0dd00b0cc9c5e25075c85f05d2e62817358d7a2b11531a8adba1cc74824a5799"


def service_sid(name):
    words = struct.unpack("<5I", sha1(name.upper().encode("utf-16le")).digest())
    return "S-1-5-80-" + "-".join(map(str, words))


def endpoint(nonce, role):
    require(role in ("observer", "issuer") and NONCE.fullmatch(nonce), "ZTF_COMBINED_PIPE_SCOPE")
    return PIPE_PREFIX + sha256(f"BKL046-SCM-QT-FIXTURE:{nonce}:{role}".encode()).hexdigest()[:32]


def scope(nonce, service, data):
    require(type(nonce) is str and NONCE.fullmatch(nonce) and service == "DSGZtfR3Op" + nonce,
            "ZTF_COMBINED_SERVICE")
    require(type(data) is dict and data.keys() == {
        "admitted", "claim", "configuration", "state", "directoryId", "original", "guardian",
        "observer", "observerPublic", "caller", "pins", "ownerSha256", "blobSha256", "logonSid",
        "observerAddress", "issuerAddress", "issuerSid"
    }, "ZTF_COMBINED_REQUEST_FIELDS")
    root = LAB / nonce
    state = Path(f"O:/BKL046-R3-QtReplica-{nonce}/state")
    claim_dir = Path(f"O:/BKL046-R3-QtReplica-{nonce}/BKL046-R3-QtClaim-{nonce}")
    require(Path(data["state"]) == state and Path(data["configuration"]["claimDirectory"]) == claim_dir,
            "ZTF_COMBINED_STATE_SCOPE")
    require(data["admitted"]["operation"] == OPERATION and data["issuerSid"] == service_sid(service) and
            LOGON.fullmatch(data["logonSid"]) and PIN.fullmatch(data["ownerSha256"]) and
            PIN.fullmatch(data["blobSha256"]), "ZTF_COMBINED_BINDING")
    for role, field in (("observer", "observerAddress"), ("issuer", "issuerAddress")):
        require(data[field] == endpoint(nonce, role), "ZTF_COMBINED_PIPE_IDENTITY")
    return root, state, claim_dir


def verify_service(service, nonce):
    require(service == "DSGZtfR3Op" + nonce and os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED",
            "ZTF_COMBINED_SERVICE")
    _, reality, _ = primitives()
    require(reality() == (0, True), "ZTF_COMBINED_RESTRICTED_SESSION")
    utility = Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe"
    result = subprocess.run([str(utility), "/user", "/fo", "csv", "/nh"],
                            capture_output=True, check=True, timeout=5,
                            env={"SystemRoot": os.environ["SystemRoot"], "WINDIR": os.environ["SystemRoot"]},
                            creationflags=subprocess.CREATE_NO_WINDOW)
    records = list(csv.reader(result.stdout.decode("ascii").splitlines()))
    require(not result.stderr and len(records) == 1 and len(records[0]) == 2 and
            records[0][1] == service_sid(service), "ZTF_COMBINED_SERVICE_SID")


def expire_close_observation(observe, stop, trace):
    def delayed(raw):
        packet = observe(raw)
        if json.loads(raw)["request"]["action"] == "CLOSE_ORIENTATION_PROBE":
            trace(1, 0, "fixture_expiry_delay_begin")
            expires = json.loads(packet)["body"]["expiresAtMs"]
            remaining = expires - utc_ms()
            require(type(expires) is int and -500 <= remaining <= 1500,
                    "ZTF_COMBINED_FIXTURE_EXPIRY_SCOPE")
            require(not stop.wait(max(remaining + 40, 0) / 1000), "ZTF_COMBINED_FIXTURE_STOPPED")
            require(utc_ms() >= expires, "ZTF_COMBINED_FIXTURE_NOT_EXPIRED")
            trace(1, 0, "fixture_expiry_delay_end")
        return packet
    return delayed


def serve_fixture(nonce, service, data, ready, *, stop, trace):
    root, state, claim_dir = scope(nonce, service, data)

    def verify():
        verify_service(service, nonce)

    verify()
    require(Path(__file__).parent == root and root.resolve(strict=True) == root and
            state.resolve(strict=True) == state and claim_dir.resolve(strict=True) == claim_dir,
            "ZTF_COMBINED_PATH_REALITY")
    blob = root / "custody" / "operator" / "fixture.dpapi"
    require(blob.resolve(strict=True) == blob, "ZTF_COMBINED_BLOB_SCOPE")
    bridge = root / "ponte-sonda.cjs"
    admission = data["admitted"]
    trust = json.loads(b64decode(data["configuration"]["trustRaw"], validate=True))
    grant = b64decode(data["configuration"]["ownerRaw"], validate=True)
    require(sha256(grant).hexdigest() == data["ownerSha256"], "ZTF_COMBINED_GRANT")
    reads = 0

    def read_blob():
        nonlocal reads
        reads += 1
        return _pinned(blob, data["blobSha256"], 2048)

    def vault(**options):
        options["request_observation"] = expire_close_observation(
            options["request_observation"], stop, trace)
        return bind_vault(**options, verify_token=verify, trace=trace)

    @contextmanager
    def open_pipe():
        with endpoint_attributes(logon_sid=data["logonSid"], service_sid=data["issuerSid"],
                                 service_is_server=True) as attrs:
            with LocalPipe(data["issuerAddress"], attrs) as pipe:
                yield pipe

    with ExitStack() as stack:
        witnesses = {}
        for role in ("original", "guardian", "observer"):
            witness = ProcessWitness(**data[role])
            stack.callback(witness.close)
            witnesses[role] = witness
        authority = ReadAuthority(state, directory_id=tuple(data["directoryId"]), reservation=admission["reservation"],
                                  original=witnesses["original"], guardian=witnesses["guardian"],
                                  caller_pid=data["caller"], record_pins=data["pins"], operation=OPERATION)
        with permit_process_observation(kernel.GetCurrentProcess(), data["logonSid"]):
            _serve(authority=RunningAuthority(authority, stop), admitted=admission, claim=data["claim"], configuration=data["configuration"],
                  observer=witnesses["observer"], observer_address=data["observerAddress"],
                  issuer_address=data["issuerAddress"], observer_public=data["observerPublic"]["publicKey"],
                  observer_sha256=data["observerPublic"]["sha256"], grant_sha256=data["ownerSha256"],
                  operator_public=trust["operator"], blob_sha256=data["blobSha256"], read_sealed=read_blob,
                  pipe_factory=open_pipe, bridge_factory=lambda: issuer_bridge(bridge, BRIDGE_SHA),
                  vault_factory=vault, ready=ready, seconds=60)
    return {"pid": os.getpid(), "serviceSid": service_sid(service), "session": 0, "restricted": True,
            "vaultReads": reads, "reservation": admission["reservation"]}
