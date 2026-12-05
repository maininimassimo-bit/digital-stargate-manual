"""Offline recovery contract for a distinct, supervised MARS commissioning attempt."""
from hashlib import sha256
import json
from uuid import UUID

RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
INTENT = "df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda"
ORIGINAL = "a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7"
INSPECTION = "509af78987e722866cdf7f3b13828fc2a973f4c176539e74c84d161cf82aceae"
AUDIT = "834db82e4af6435e4903ddb6f39a29a213d13ca06a70fb275ca46dcdcF44947E".lower()
ABSENT = {key: True for key in ("probe-dispatch.json", "probe-terminal.json", "probe-result.json")}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def record_candidate(inspection_bytes, audit_bytes, attempt_id):
    """Describe the candidate without creating an intent, marker, or authorization."""
    need(sha256(inspection_bytes).hexdigest() == INSPECTION, "INSPECTION_PIN")
    need(sha256(audit_bytes).hexdigest() == AUDIT, "AUDIT_PIN")
    inspection = json.loads(inspection_bytes)
    need(
        inspection["schema"] == "BKL046_MARS_POSTBOOT_INSPECTION_ONLY_V2"
        and inspection["bootId"] == 24
        and inspection["installedFilesVerified"] == 800
        and inspection["observedAbsent"] == ABSENT
        and inspection["intentSha256"] == INTENT
        and inspection["r4ActiveSha256"] == ACTIVE
        and all(inspection[key] is False for key in (
            "auditPolicyBeforeBoot24Verified", "previousBootWithoutStartProven",
            "dispatchAuthorized", "serviceStarted", "pixInsightStarted"
        )),
        "INSPECTION_SCOPE",
    )
    need(isinstance(attempt_id, UUID) and attempt_id.version == 4 and str(attempt_id) != RESERVATION,
         "ATTEMPT_ID")
    return {
        "schema": "BKL046_MARS_RECOVERY_DESIGN_V1",
        "attempt": str(attempt_id),
        "host": "DSG-SHARED",
        "observedBootId": inspection["bootId"],
        "reservation": RESERVATION,
        "activeAndAcquiredSha256": ACTIVE,
        "originalSha256": ORIGINAL,
        "historicalIntentSha256": INTENT,
        "inspectionSha256": INSPECTION,
        "historicalAuditSha256": AUDIT,
        "priorStartExclusionProven": False,
        "dispatchAuthorized": False,
        "pixInsightAuthorized": False,
    }