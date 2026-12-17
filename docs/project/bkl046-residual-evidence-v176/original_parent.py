"""Recheck the R4 barrier on the original parent before publishing its binding."""

from hashlib import sha256
from pathlib import Path
import json

from binding import DESCRIPTOR_SHA256, OPERATIONS, R4_MANIFEST_SHA256, record, require
from collect_binding import ACTIVE_FIELDS, ROOT, read_records, read_stable
from parent_barrier import wait_for_original_bound


def verify_parent_binding(bank, state):
    require(sha256(Path(__file__).with_name("review-input.json").read_bytes()).hexdigest() == DESCRIPTOR_SHA256,
            "PARENT_DESCRIPTOR_BYTES")
    frame = wait_for_original_bound(bank)
    first = read_stable(state / "active.json")
    lease = record(first[0], ACTIVE_FIELDS)
    guardian = lease["coordinatorPid"]
    require(type(guardian) is int and 0 < guardian < 2**32
            and guardian not in (frame["pid"], frame["callerPid"]), "INVALID_GUARDIAN")
    records = read_records(state, guardian)
    require(first == records[0] and records == read_records(state, guardian),
            "PARENT_REGISTRY_UNSTABLE")
    active, acquired, original = (item[0] for item in records)
    require(active == acquired and sha256(active).hexdigest() == frame["activeSha256"]
            and sha256(original).hexdigest() == frame["originalSha256"], "PARENT_REGISTRY_PIN")
    require(lease["protocol"] == "DSG_PI_SERIAL_V1" and lease["milestone"] == "BKL-046"
            and lease["operation"] == OPERATIONS[bank]
            and lease["reservation"] == frame["reservation"], "PARENT_FOREIGN_RESERVATION")
    value = record(original, {"pid", "creationFiletime", "callerPid"})
    require(all(type(item) is int for item in value.values()) and value == {
        "pid": frame["pid"], "creationFiletime": int(frame["creationFiletime"]),
        "callerPid": frame["callerPid"]
    }, "PARENT_ORIGINAL_RECORD_MISMATCH")
    return {
        "schema": "BKL046_DRIZZLE_CENTERING_GUARDIAN_CONTEXT_V1", "bank": bank,
        "operation": OPERATIONS[bank], "descriptorSha256": DESCRIPTOR_SHA256, "reservation": frame["reservation"],
        "commonR4ManifestSha256": R4_MANIFEST_SHA256, "activeSha256": frame["activeSha256"],
        "originalSha256": frame["originalSha256"],
        "originalParent": {"pid": frame["pid"], "creationFiletime": frame["creationFiletime"]},
        "guardianPid": guardian, "operatorPid": frame["callerPid"],
        "nativeAdmissionGrantedByThisFunction": False
    }


def original_binding(bank):
    """Return evidence inside the parent, using only the canonical R4 location."""
    return verify_parent_binding(bank, ROOT / "state")


def write_new(output, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")
    with (Path(output) / "native-binding.json").open("xb") as stream:
        stream.write(raw)
    return sha256(raw).hexdigest()