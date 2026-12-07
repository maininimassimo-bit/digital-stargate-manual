"""Produce the Gaia artifact for the active Orion slot and retain it via HeldArtifacts."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re

ROLE = "gaiaObservation"
OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
SLOT_KEYS = {"operation", "request", "reservation", "session", "field", "invocation"}
IDENTITY_KEYS = {"operation", "request", "reservation", "session", "invocation"}
LIMIT = 8192
SCHEMA = "BKL046_ZTF_GAIA_OBSERVATION_V1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def reject_duplicates(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "GAIA_DUPLICATE_KEY")
    return value


def validate_observation(raw, *, slot, subject_sha256, descriptor_sha256, nonce, paths, cone_ids):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT
            and all(32 <= item <= 126 for item in raw), "GAIA_WIRE")
    require(set(slot) == SLOT_KEYS and slot["field"] == "Orion" and slot["operation"] == OPERATION
            and type(slot["session"]) is int and slot["session"] > 0
            and all(type(slot[key]) is str and re.fullmatch(r"[!-~]{1,128}", slot[key])
                    for key in ("request", "invocation"))
            and re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", slot["reservation"])
            and re.fullmatch(r"[a-f0-9]{64}", subject_sha256)
            and re.fullmatch(r"[a-f0-9]{64}", descriptor_sha256)
            and re.fullmatch(r"[a-f0-9]{32}", nonce), "GAIA_BINDING")
    expected = {key: slot[key] for key in IDENTITY_KEYS}
    expected.update(schema=SCHEMA, subjectSha256=subject_sha256, descriptorSha256=descriptor_sha256, nonce=nonce)
    data = json.loads(raw, object_pairs_hook=reject_duplicates)
    require(type(data) is dict and set(data) == set(expected) | {"before", "after", "cones"}
            and all(type(data[key]) is type(item) and data[key] == item for key, item in expected.items()),
            "GAIA_SCOPE")
    normalized = sorted(str(path).replace("\\", "/").lower() for path in paths)
    names = [f"gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1, 5)]
    require(len(normalized) == 4 and len(set(normalized)) == 4
            and sorted(path.rsplit("/", 1)[-1] for path in normalized) == names
            and all(re.fullmatch(r"(?:[a-z]:/|//[^/]+/[^/]+/)[!-~]+", path)
                    and all(part not in {".", ".."} for part in path.split("/")) for path in normalized)
            and not any(path.startswith("//?/") for path in normalized), "GAIA_EXPECTED_PATHS")
    for profile in (data["before"], data["after"]):
        require(type(profile) is dict and set(profile) == {"paths", "grid", "spectrumBits"}
                and profile["paths"] == normalized and profile["grid"] == [336, 2, 343]
                and type(profile["spectrumBits"]) is int and profile["spectrumBits"] == 8,
                "GAIA_PROFILE")
    rows = data["cones"]
    require(type(rows) is list and len(rows) == len(cone_ids) == len(set(cone_ids)) == 17, "GAIA_CONES")
    for row, expected_id in zip(rows, cone_ids):
        require(type(row) is dict and set(row) == {"id", "sourceCount", "withFiniteSpectrum"}
                and row["id"] == expected_id, "GAIA_CONES")
        count, spectra = row["sourceCount"], row["withFiniteSpectrum"]
        require(type(count) is type(spectra) is int and 0 < spectra <= count <= 50000, "GAIA_COUNTS")


def capture_observation(raw, *, root, slot, subject_sha256, descriptor_sha256, nonce, paths, cone_ids,
                        owner, safe_path, assert_live, stat_identity, bind_created):
    """Call from the admitted parent that owns the validated reservation root and slot."""
    require(assert_live(slot) is True, "GAIA_ADMISSION")
    validate_observation(raw, slot=slot, subject_sha256=subject_sha256, descriptor_sha256=descriptor_sha256,
                         nonce=nonce, paths=paths, cone_ids=cone_ids)
    root = Path(root)
    leaf = root / "stage-1-gaia-observation.json"
    require(root.is_absolute() and root.drive.upper() == "O:" and root.name == slot["reservation"]
            and safe_path(root) == root, "GAIA_ARTIFACT_PATH")
    require(assert_live(slot) is True, "GAIA_ADMISSION")
    with leaf.open("xb") as writer:
        writer.write(raw)
        writer.flush()
        os.fsync(writer.fileno())
        created = stat_identity(os.fstat(writer.fileno()))
    require(assert_live(slot) is True, "GAIA_ADMISSION")
    require(safe_path(leaf) == leaf, "GAIA_ARTIFACT_PATH")
    bind_created(slot, ROLE, created)
    pin = sha256(raw).hexdigest()
    require(owner.read(slot, ROLE, len(raw), pin) == raw, "GAIA_ARTIFACT_READBACK")
    capture = owner.stage_pin(slot, ROLE)
    return dict(catalogProfileVerified=True, queryCones=len(cone_ids), capture=capture)
