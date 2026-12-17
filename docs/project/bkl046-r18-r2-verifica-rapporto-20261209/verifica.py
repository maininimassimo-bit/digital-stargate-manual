"""Check the evidence fields required by the approved R18 diagnostic."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SCHEMA = "BKL046_R18_PRIVATE_STATION_RETAINED_RUNTIME_V6_R4"
PROTOCOL = "7ba5be35461540513c29708a704db38bf568cb8b73a79b8e3651d3f79e29a2f9"
CANDIDATE = "782ba5c18562425d6254c30b6b5007a961f157f4f14552b872f2a314430a62e3"
WORKER = "3aeee569c0f38ca86701578f2db08d8b3dfb72c6144f79569348d9746274399b"
RIGHTS = ("READ_CONTROL", "READATTRIBUTES", "GLOBALATOMS", "ENUMERATE")
PROFILES = ("control", "restricted")
STATIONS = ("roleGranted", "roleAbsent")
LIBRARIES = ("win32u.dll", "gdi32.dll", "user32.dll", "ole32.dll")
MISMATCHES = ["desktop", "nonce", "pid", "session", "station"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def integer(value, expected):
    return type(value) is int and value == expected


def fields(value, names):
    return isinstance(value, dict) and set(value) == set(names)


def validate(record):
    require(isinstance(record, dict) and record.get("schema") == SCHEMA
            and record.get("protocolSha256") == PROTOCOL, "REPORT_SCOPE")
    require(record.get("productionQualified") is False and integer(record.get("nativeExecutions"), 0)
            and integer(record.get("signatures"), 0), "DIAGNOSTIC_SCOPE")
    require(record.get("retainedRuntimeReadbackMatched") is True
            and integer(record.get("fixtureStationsRetired"), 2), "CUSTODY_OR_RETIREMENT")
    require("synchronousCreationRefusal" in record and record["synchronousCreationRefusal"] is None
            and record.get("brokerSignalFailed") is False
            and "brokerSignalWinError" in record and record["brokerSignalWinError"] is None,
            "INCOMPLETE_EXECUTION")
    broker = record.get("brokerTerminal")
    require(isinstance(broker, dict) and integer(broker.get("exitCode"), 0), "BROKER_TERMINAL")
    require(record.get("restrictedSameChildStationAndLibrariesPassed") is True, "RESTRICTED_STATION_RESULT")
    boundary = record.get("installedDirectoryAccess")
    require(fields(boundary, ("accessDeniedCodes", "checked", "expectedWin32"))
            and boundary["accessDeniedCodes"] == ["addFile", "addDirectory", "delete"]
            and integer(boundary["checked"], 58) and integer(boundary["expectedWin32"], 5),
            "INSTALLED_RUNTIME_BOUNDARY")
    access = record.get("access")
    require(fields(access, PROFILES), "RIGHTS_PROFILES")
    for profile in PROFILES:
        require(fields(access[profile], STATIONS), "RIGHTS_STATIONS")
        for station in STATIONS:
            rights = access[profile][station]
            require(fields(rights, RIGHTS) and all(type(value) is bool for value in rights.values()),
                    "RIGHTS_FIELDS")
            if profile == "restricted":
                require(all(value is (station == "roleGranted") for value in rights.values()),
                        "RIGHTS_DISCRIMINATION")

    matrix = record.get("childAttestation")
    require(isinstance(matrix, list) and len(matrix) == 4, "CHILD_MATRIX_LENGTH")
    expected = [(p, s) for p in PROFILES for s in STATIONS]
    for row, (profile, station) in zip(matrix, expected, strict=True):
        require(isinstance(row, dict) and (row.get("profile"), row.get("station")) == (profile, station),
                "CHILD_MATRIX_IDENTITY")
        proof = row.get("proof")
        require(isinstance(proof, dict) and proof.get("restrictedListVerified") is True, "CHILD_TOKEN")
        code = proof.get("exitCode")
        require(type(code) is int and 0 <= code <= 0xffffffff, "CHILD_EXIT")
        if profile == "control" or station == "roleGranted":
            libs = proof.get("nativeLibraries")
            require(integer(code, 37) and proof.get("interpreterVerified") is True
                    and proof.get("userObjectsVerified") is True and proof.get("activeInputDesktop") is False
                    and fields(libs, ("gdi32.dll", "ole32.dll"))
                    and all(integer(value, 0) for value in libs.values())
                    and proof.get("mismatchesRejected") == MISMATCHES, "POSITIVE_CHILD_ATTESTATION")

    evidence = record.get("records")
    require(isinstance(evidence, list) and len(evidence) == 16, "LOADER_MATRIX_LENGTH")
    for row, (profile, station, target) in zip(
            evidence, ((p, s, lib) for p, s in expected for lib in LIBRARIES), strict=True):
        require(isinstance(row, dict) and (row.get("profile"), row.get("station"), row.get("target"))
                == (profile, station, target), "LOADER_MATRIX_IDENTITY")
        code = row.get("exitCode")
        require(type(code) is int and 0 <= code <= 0xffffffff
                and (profile != "control" or code == 37), "LOADER_EXIT")

    journal = record.get("journalWitness")
    require(fields(journal, ("workerSha256", "cases", "passed")) and journal["workerSha256"] == WORKER
            and journal["passed"] is True, "JOURNAL_WORKER")
    cases = journal["cases"]
    require(isinstance(cases, list) and len(cases) == 2, "JOURNAL_CASE_COUNT")
    for row, granted in zip(cases, (True, False), strict=True):
        require(fields(row, ("granted", "expectedRead", "journalUnchanged", "sameChildPrivateDesktop", "readback"))
                and row["granted"] is granted and row["expectedRead"] is granted
                and row["journalUnchanged"] is True and row["sameChildPrivateDesktop"] is True,
                "JOURNAL_CONTEXT")
        rb = row["readback"]
        expected_keys = {"matched", "wellFormed", "observedAllowed"}
        expected_keys.update(("fieldsMatched",) if granted else ("errno", "winerror"))
        require(fields(rb, expected_keys) and rb["matched"] is True and rb["wellFormed"] is True
                and rb["observedAllowed"] is granted, "JOURNAL_READBACK")
        if granted:
            matches = rb["fieldsMatched"]
            require(fields(matches, ("bytes", "volume", "inode"))
                    and all(v is True for v in matches.values()), "JOURNAL_IDENTITY")
        else:
            require(integer(rb["errno"], 13) and rb["winerror"] is None, "JOURNAL_DENIAL")
    return {"contentMeetsDiagnosticChecks": True, "provenanceVerifiedByThisTool": False,
            "productionQualified": False, "admissionAuthorized": False}


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "DUPLICATE_JSON_FIELD")
        result[key] = value
    return result


def numeric_constant(_text):
    raise ValueError("NONFINITE_JSON")


def inspect(path):
    raw = path.read_bytes()
    require(len(raw) <= 1024 * 1024, "REPORT_TOO_LARGE")
    record = json.loads(raw, object_pairs_hook=unique, parse_constant=numeric_constant)
    return dict(validate(record), reportSha256=sha256(raw).hexdigest(), expectedCandidateSha256=CANDIDATE)


if __name__ == "__main__":
    try:
        print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True))
    except (ValueError, OSError) as exc:
        print(json.dumps({"contentMeetsDiagnosticChecks": False, "error": str(exc),
                          "admissionAuthorized": False}, sort_keys=True))
        raise SystemExit(2)