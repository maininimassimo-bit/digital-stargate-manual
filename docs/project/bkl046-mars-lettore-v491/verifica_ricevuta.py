"""Check the exact protected recovery evidence before any downstream handoff."""
from hashlib import sha256
import json
import re

HEX = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(raw, limit, *, compact=True):
    need(0 < len(raw) <= limit, "RECOVERY_READ_SIZE")
    row = json.loads(raw)
    need(isinstance(row, dict), "RECOVERY_READ_OBJECT")
    separators = (",", ":") if compact else None
    encoded = (json.dumps(row, sort_keys=True, separators=separators, allow_nan=False) + "\n").encode()
    need(raw == encoded, "RECOVERY_READ_ENCODING")
    return row


def verify(candidate, marker_raw, terminal_raw, report_raw, *,
           terminal_sha256, service, manifest_sha256):
    """Call only with a pinned design, trusted terminal hash and protected reads."""
    need(digest(terminal_raw) == terminal_sha256 and HEX.fullmatch(manifest_sha256),
         "RECOVERY_READ_PINS")
    marker = canonical(marker_raw, 4096)
    terminal = canonical(terminal_raw, 16384)
    design = canonical(candidate, 4096)
    marker_fields = {
        "attempt": design["attempt"], "designSha256": digest(candidate),
        "bootId": design["observedBootId"], "reservation": design["reservation"],
        "activeSha256": design["activeAndAcquiredSha256"], "originalSha256": design["originalSha256"],
        "historicalIntentSha256": design["historicalIntentSha256"], "priorStartExclusionProven": False,
    }
    need(design["schema"] == "BKL046_MARS_RECOVERY_DESIGN_V1"
         and design["dispatchAuthorized"] is False and design["pixInsightAuthorized"] is False
         and design["priorStartExclusionProven"] is False, "RECOVERY_READ_DESIGN")
    need(type(design["observedBootId"]) is int and design["observedBootId"] > 0
         and type(marker["bootId"]) is int and marker["priorStartExclusionProven"] is False
         and marker == {"schema": "BKL046_MARS_RECOVERY_DISPATCH_ONCE_V1", **marker_fields},
         "RECOVERY_READ_MARKER")
    terminal_fields = set(marker_fields) | {
        "schema", "dispatchMarkerSha256", "serviceCommissioningObserved", "canonicallyAdmitted",
        "pixInsightStarted", "boundReceiptUtf8", "boundReceiptSha256", "resultSha256",
        "observedProcess", "observedStopFiletime",
    }
    need(set(terminal) == terminal_fields and type(terminal["bootId"]) is int
         and terminal["priorStartExclusionProven"] is False
         and terminal["schema"] == "BKL046_MARS_RECOVERY_TERMINAL_V1"
         and all(terminal[key] == value for key, value in marker_fields.items())
         and terminal["dispatchMarkerSha256"] == digest(marker_raw)
         and terminal["serviceCommissioningObserved"] is True
         and terminal["canonicallyAdmitted"] is False and terminal["pixInsightStarted"] is False,
         "RECOVERY_READ_TERMINAL")
    bound_raw = terminal["boundReceiptUtf8"].encode()
    bound = canonical(bound_raw, 8192)
    need(bound["schema"] == "BKL046_PJSR_PROBE_TERMINAL_EVIDENCE_V1"
         and bound["host"] == design["host"] and bound["service"] == service
         and bound["manifestSha256"] == manifest_sha256
         and digest(bound_raw) == terminal["boundReceiptSha256"]
         and bound["attemptSha256"] == marker_fields["historicalIntentSha256"]
         and bound["activeSha256"] == marker_fields["activeSha256"]
         and bound["resultSha256"] == terminal["resultSha256"] == digest(report_raw),
         "RECOVERY_READ_BINDER")
    process = bound["observedProcess"]
    terminal_process = terminal["observedProcess"]
    need(process == terminal_process
         and all(type(terminal_process[key]) is type(process[key]) for key in process)
         and set(process) == {"pid", "session", "bootId", "sequence", "createdFiletime"}
         and type(process["pid"]) is int and process["pid"] > 0
         and type(process["bootId"]) is int and process["bootId"] == marker_fields["bootId"]
         and type(process["session"]) is int and process["session"] == 0
         and all(re.fullmatch(r"[1-9][0-9]*", text) for text in
                 (process["sequence"], process["createdFiletime"], bound["reportBirthFiletime"],
                  bound["reportWriteFiletime"], bound["observedStopFiletime"]))
         and int(process["createdFiletime"]) <= int(bound["reportBirthFiletime"])
         <= int(bound["reportWriteFiletime"]) <= int(bound["observedStopFiletime"])
         and bound["observedStopFiletime"] == terminal["observedStopFiletime"], "RECOVERY_READ_PROCESS")
    report = canonical(report_raw, 16384, compact=False)
    need(report["schema"] == "BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1"
         and report["r4ReadOnly"]["activeSha256"] == marker_fields["activeSha256"]
         and report["allR4WritesDenied"] is True and report["canonicallyAdmitted"] is False
         and report["pixInsightStarted"] is False, "RECOVERY_READ_REPORT")
    return {"attempt": marker["attempt"], "terminalSha256": terminal_sha256,
            "resultSha256": bound["resultSha256"], "observedPid": process["pid"],
            "canonicallyAdmitted": False, "pixInsightStarted": False}