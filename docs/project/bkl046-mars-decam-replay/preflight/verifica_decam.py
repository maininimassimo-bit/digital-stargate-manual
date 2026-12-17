"""Diagnostic classifier for the frozen DECam pair.

The caller supplies evidence authenticated by the launcher and the approved
settings digest and diagnostic rules. This module cannot authorize a launch.
"""
import json
from hashlib import sha256
from verifica_esiti import DIGEST, evaluate_pair

INPUTS = {
    "Orion": "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
    "M20": "298d256b6a64455461c318a2a77b184a68db9b660f1eb5565270667326da475f",
}
CATALOG = "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
PIXINSIGHT = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"


def _unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("DECAM_DUPLICATE_RECEIPT_KEY")
        values[key] = value
    return values


def _check_calibration(record, receipt_bytes, calibrated_image):
    scope = record["scope"]
    if (type(receipt_bytes) is not bytes or
            sha256(receipt_bytes).hexdigest() != scope["spfcReceiptSha256"]):
        raise ValueError("DECAM_SPFC_RECEIPT_BYTES")
    receipt = json.loads(receipt_bytes, object_pairs_hook=_unique_keys)
    if type(receipt) is not dict:
        raise ValueError("DECAM_SPFC_RECEIPT_FORMAT")
    expected = {key: value for key, value in scope.items() if key != "spfcReceiptSha256"}
    if receipt.get("scope") != expected:
        raise ValueError("DECAM_SPFC_SCOPE")
    if receipt.get("executeGlobal") is not True or receipt.get("isValid") is not True:
        raise ValueError("DECAM_SPFC_NOT_VALID")
    if (type(calibrated_image) is not bytes or not calibrated_image or
            sha256(calibrated_image).hexdigest() != scope["calibratedImageSha256"]):
        raise ValueError("DECAM_SPFC_OUTPUT_BYTES")
    end, start = receipt.get("endOrdinal"), record["startOrdinal"]
    if type(end) is not int or type(start) is not int or not 0 <= end < start:
        raise ValueError("DECAM_SPFC_ORDER")
    return end


def evaluate_decam(positive, negative, *, calibration_bytes, calibrated_images, settings_sha256, **evidence):
    if not DIGEST.fullmatch(settings_sha256):
        raise ValueError("DECAM_SETTINGS_FORMAT")
    if set(calibration_bytes) != set(INPUTS) or set(calibrated_images) != set(INPUTS):
        raise ValueError("DECAM_SPFC_PAIR_REQUIRED")
    if positive["scope"]["calibratedImageSha256"] == negative["scope"]["calibratedImageSha256"]:
        raise ValueError("DECAM_SPFC_OUTPUT_REUSED")
    for field, record in zip(INPUTS, (positive, negative)):
        scope = record["scope"]
        expected = (field, INPUTS[field], CATALOG, PIXINSIGHT, settings_sha256)
        actual = tuple(scope[key] for key in ("field", "inputSha256", "catalogSha256",
                                               "pixInsightSha256", "settingsSha256"))
        if actual != expected:
            raise ValueError("DECAM_FROZEN_SCOPE")
        end = _check_calibration(record, calibration_bytes[field], calibrated_images[field])
        if field == "Orion":
            start, finish = record["startOrdinal"], record["endOrdinal"]
            if type(finish) is not int or not start < finish:
                raise ValueError("DECAM_INVOCATION_ORDER")
        if field == "M20" and evidence["model_readback"] is not None:
            read_end = evidence["model_readback"]["endOrdinal"]
            if type(read_end) is not int or not read_end < end:
                raise ValueError("DECAM_SPFC_ORDER")
    return evaluate_pair(positive, negative, fields=tuple(INPUTS), **evidence)