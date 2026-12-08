"""Read-only preflight for the signed MARS/ZTF orientation launcher.

The bridge verifies the exact signed subject before the controller can consume
its grant. The caller supplies the externally attested trust hash and paths to
the pre-reviewed launcher manifest and exact installed assets.
"""
from base64 import b64encode
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess

from conferma import PIN, require, wire
from permessi_sonda import ProbeAuthority
from verifica import OPERATION

ASSETS = ("launcherSha256", "pixInsightSha256", "r4ManifestSha256", "frozenInputsSha256")
PACKETS = ("trustRaw", "subjectRaw", "arbRaw", "rqRaw", "enrollmentRaw", "ownerRaw")


def installed_pins(assets):
    require(set(assets) == set(ASSETS), "ZTF_ORIENTATION_PREFLIGHT_ASSETS")
    pins = {}
    for key in ASSETS:
        path = Path(assets[key])
        require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file(),
                "ZTF_ORIENTATION_PREFLIGHT_ASSET_PATH")
        with path.open("rb") as stream:
            pins[key] = file_digest(stream, "sha256").hexdigest()
    return pins


def canonical_subject(pins):
    require(set(pins) == set(ASSETS) and all(PIN.fullmatch(pins[key]) for key in ASSETS),
            "ZTF_ORIENTATION_PREFLIGHT_PINS")
    return wire(dict(schema="ZTF_ORIENTATION_SUBJECT_V1", operation=OPERATION,
                     host="DSG-SHARED", qualification="READ_ONLY_ORIENTATION", **pins))


def signed_configuration(assets, packets, trust_sha256, claim_directory, claim_identity):
    require(set(packets) == set(PACKETS) and all(
            isinstance(packets[key], bytes) and 0 < len(packets[key]) <= 24576 for key in PACKETS),
            "ZTF_ORIENTATION_PREFLIGHT_PACKETS")
    require(PIN.fullmatch(trust_sha256) and sha256(packets["trustRaw"]).hexdigest() == trust_sha256,
            "ZTF_ORIENTATION_PREFLIGHT_TRUST")
    pins = installed_pins(assets)
    subject = canonical_subject(pins)
    require(subject == packets["subjectRaw"], "ZTF_ORIENTATION_PREFLIGHT_SUBJECT")
    return dict({key: b64encode(packets[key]).decode("ascii") for key in PACKETS},
                trustSha256=trust_sha256, subjectSha256=sha256(subject).hexdigest(),
                installed=pins, claimDirectory=str(claim_directory), claimIdentity=claim_identity)


def verify_signed_configuration(node, bridge, configuration):
    """Use only the configure/shutdown protocol. No claim or callbacks are available."""
    require(Path(node).is_absolute() and Path(bridge).is_absolute(),
            "ZTF_ORIENTATION_PREFLIGHT_RUNTIME")
    frames = (
        dict(sequence=1, action="configure", args=[configuration]),
        dict(sequence=2, action="shutdown", args=[]),
    )
    raw = b"".join(wire(frame) + b"\n" for frame in frames)
    require(all(len(wire(frame)) + 1 <= 65536 for frame in frames),
            "ZTF_ORIENTATION_PREFLIGHT_FRAME")
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    proc = subprocess.run([str(node), str(bridge)], input=raw, env=env,
                          capture_output=True, timeout=10)
    require(proc.returncode == 0 and not proc.stderr and len(proc.stdout) <= 4096,
            "ZTF_ORIENTATION_PREFLIGHT_BRIDGE")
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    if replies and replies[0].get("ok") is False:
        reason = replies[0].get("reason")
        require(isinstance(reason, str) and reason.isascii(), "ZTF_ORIENTATION_PREFLIGHT_REPLY")
        raise ValueError(reason)
    require(replies == [dict(sequence=i, ok=True, result=True) for i in (1, 2)],
            "ZTF_ORIENTATION_PREFLIGHT_REPLY")
    return True
