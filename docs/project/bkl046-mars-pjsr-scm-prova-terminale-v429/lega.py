"""Bind a commissioning result and a live SCM observation to one probe attempt."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import stat


SERVICE = "DSGMarsPjsrIssuer"
HOST = "DSG-SHARED"
PROBE = "d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)
OFFSET = 116444736000000000
STAMP = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.(\d{7})Z")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "PJSR_PROBE_DUPLICATE")
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=no_duplicates)


def filetime(stamp):
    match = STAMP.fullmatch(stamp)
    need(match is not None, "PJSR_PROBE_UTC")
    moment = datetime.strptime(match[1], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    elapsed = moment - EPOCH
    return (elapsed.days * 86400 + elapsed.seconds) * 10000000 + int(match[2])


def bounded_file(path, limit):
    def metadata():
        info = path.lstat()
        need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
             and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
             and 0 < info.st_size <= limit, "PJSR_PROBE_FILE_KIND")
        return (info.st_dev, info.st_ino, info.st_size, info.st_birthtime_ns, info.st_mtime_ns)

    first = metadata()
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    need(len(raw) == first[2] and metadata() == first, "PJSR_PROBE_FILE_DRIFT")
    return raw, tuple(OFFSET + stamp // 100 for stamp in first[-2:])


def validate(intent_raw, report_raw, readback, observed, *, boot_id, observed_stop, report_times):
    attempt = decode(intent_raw)
    need(set(attempt) == {"schema", "host", "service", "startedNotBeforeUtc", "activeSha256",
                          "commissioningManifestSha256"}
         and attempt["schema"] == "BKL046_PJSR_PROBE_START_INTENT_V1" and attempt["host"] == HOST
         and attempt["service"] == SERVICE and attempt["activeSha256"] == ACTIVE
         and attempt["commissioningManifestSha256"] == PROBE, "PJSR_PROBE_INTENT")
    floor = filetime(attempt["startedNotBeforeUtc"])
    report_pin = sha256(report_raw).hexdigest()
    need(readback["mode"] == "After" and readback["filesVerified"] == 800
         and readback["resultSha256"] == report_pin and readback["canonicalUnchanged"] is True
         and readback["serviceStopped"] is True and readback["started"] is False,
         "PJSR_PROBE_INDEPENDENT_READBACK")
    need(observed["service"] == SERVICE and observed["state"] == "Stopped"
         and type(observed["exitCode"]) is int and observed["exitCode"] == 0
         and type(observed["serviceExit"]) is int and observed["serviceExit"] == 0, "PJSR_PROBE_SCM_STOP")
    process = observed["process"]
    need(set(process) == {"pid", "session", "bootId", "sequence", "createdFiletime"}
         and type(process["pid"]) is int and process["pid"] > 0
         and type(boot_id) is int and boot_id > 0 and type(process["bootId"]) is int
         and process["bootId"] == boot_id and type(process["session"]) is int and process["session"] == 0
         and re.fullmatch(r"[1-9]\d*", process["sequence"])
         and re.fullmatch(r"[1-9]\d*", process["createdFiletime"]), "PJSR_PROBE_PROCESS")
    created = int(process["createdFiletime"])
    born, modified = report_times
    need(floor <= created <= born <= modified <= observed_stop, "PJSR_PROBE_TIMELINE")
    report = decode(report_raw)
    need(report["schema"] == "BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1"
         and report["allR4WritesDenied"] is True and report["canonicallyAdmitted"] is False
         and report["pixInsightStarted"] is False and report["r4ReadOnly"]["activeSha256"] == ACTIVE,
         "PJSR_PROBE_REPORT")
    record = {
        "schema": "BKL046_PJSR_PROBE_TERMINAL_EVIDENCE_V1",
        "host": HOST, "service": SERVICE, "manifestSha256": PROBE, "activeSha256": ACTIVE,
        "attemptSha256": sha256(intent_raw).hexdigest(), "resultSha256": report_pin,
        "observedProcess": process, "observedStopFiletime": str(observed_stop),
        "reportBirthFiletime": str(born), "reportWriteFiletime": str(modified),
    }
    encoded = (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    return encoded, sha256(encoded).hexdigest()


def read_and_bind(control, readback, observed, *, boot_id, observed_stop):
    """Call from protected orchestration after pinned v390 and live v421 checks."""
    root = Path(control)
    need(root.is_absolute() and root.resolve(strict=True) == root, "PJSR_PROBE_ROOT")
    output = root / "probe-output"
    for folder in (*root.parents, root, output):
        info = folder.lstat()
        need(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
             "PJSR_PROBE_ROOT")
    intent_raw, _ = bounded_file(root / "start-intent.json", 2048)
    report_raw, times = bounded_file(output / "probe-result.json", 16384)
    return validate(intent_raw, report_raw, readback, observed, boot_id=boot_id,
                    observed_stop=observed_stop, report_times=times)

