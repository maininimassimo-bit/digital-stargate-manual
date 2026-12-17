"""Exercise the report verifier with isolated positive and negative records."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import verifica as v


def fixture():
    expected = [(p, s) for p in v.PROFILES for s in v.STATIONS]
    tables = [{"profile": p, "station": s, "proof": {
        "restrictedListVerified": True, "exitCode": 37,
        "interpreterVerified": True, "userObjectsVerified": True, "activeInputDesktop": False,
        "nativeLibraries": {"gdi32.dll": 0, "ole32.dll": 0}, "mismatchesRejected": v.MISMATCHES,
    }} for p, s in expected]
    tables[-1]["proof"] = {"restrictedListVerified": True, "exitCode": 0xC0000022,
                           "interpreterVerified": False, "userObjectsVerified": False}
    cases = [{"granted": role, "expectedRead": role, "journalUnchanged": True,
              "sameChildPrivateDesktop": True, "readback": {
                  "matched": True, "wellFormed": True, "observedAllowed": role,
                  **({"fieldsMatched": {"bytes": True, "volume": True, "inode": True}}
                     if role else {"errno": 13, "winerror": None})}}
             for role in (True, False)]
    return {"schema": v.SCHEMA, "protocolSha256": v.PROTOCOL, "nativeExecutions": 0, "signatures": 0,
            "productionQualified": False, "retainedRuntimeReadbackMatched": True, "fixtureStationsRetired": 2,
            "synchronousCreationRefusal": None, "brokerSignalFailed": False, "brokerSignalWinError": None,
            "brokerTerminal": {"exitCode": 0}, "restrictedSameChildStationAndLibrariesPassed": True,
            "installedDirectoryAccess": {"accessDeniedCodes": ["addFile", "addDirectory", "delete"],
                                         "checked": 58, "expectedWin32": 5},
            "access": {p: {s: {k: (p == "control" or s == "roleGranted") for k in v.RIGHTS}
                           for s in v.STATIONS} for p in v.PROFILES}, "childAttestation": tables,
            "records": [{"profile": p, "station": s, "target": name, "exitCode": 37 if p == "control" else 5}
                        for p, s in expected for name in v.LIBRARIES],
            "journalWitness": {"workerSha256": v.WORKER, "cases": cases, "passed": True}}


def replace(value, path, replacement):
    result = deepcopy(value)
    target = result
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = replacement
    return result


def main():
    clean = fixture()
    cases = [
        (("schema",), "preflight", "REPORT_SCOPE"),
        (("protocolSha256",), "0"*64, "REPORT_SCOPE"),
        (("productionQualified",), True, "DIAGNOSTIC_SCOPE"),
        (("nativeExecutions",), False, "DIAGNOSTIC_SCOPE"),
        (("retainedRuntimeReadbackMatched",), False, "CUSTODY_OR_RETIREMENT"),
        (("fixtureStationsRetired",), 1, "CUSTODY_OR_RETIREMENT"),
        (("synchronousCreationRefusal",), {"winerror": 5}, "INCOMPLETE_EXECUTION"),
        (("brokerSignalFailed",), True, "INCOMPLETE_EXECUTION"),
        (("brokerTerminal", "exitCode"), 259, "BROKER_TERMINAL"),
        (("brokerTerminal", "exitCode"), 0.0, "BROKER_TERMINAL"),
        (("restrictedSameChildStationAndLibrariesPassed",), False, "RESTRICTED_STATION_RESULT"),
        (("installedDirectoryAccess", "checked"), 58.0, "INSTALLED_RUNTIME_BOUNDARY"),
        (("access", "restricted", "roleAbsent", "ENUMERATE"), True, "RIGHTS_DISCRIMINATION"),
        (("childAttestation", 2, "proof", "activeInputDesktop"), True, "POSITIVE_CHILD_ATTESTATION"),
        (("childAttestation", 2, "proof", "restrictedListVerified"), 1, "CHILD_TOKEN"),
        (("records", 0, "target"), "ole32.dll", "LOADER_MATRIX_IDENTITY"),
        (("records", 0, "exitCode"), 0, "LOADER_EXIT"),
        (("records",), [], "LOADER_MATRIX_LENGTH"),
        (("journalWitness", "workerSha256"), "0"*64, "JOURNAL_WORKER"),
        (("journalWitness", "cases", 0, "sameChildPrivateDesktop"), False, "JOURNAL_CONTEXT"),
        (("journalWitness", "cases", 0, "readback", "fieldsMatched", "inode"), False, "JOURNAL_IDENTITY"),
        (("journalWitness", "cases", 1, "readback", "errno"), 13.0, "JOURNAL_DENIAL"),
        (("journalWitness", "cases", 1, "readback", "observedAllowed"), 0, "JOURNAL_READBACK"),
    ]
    tested = []
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "report.json"
        source.write_text(json.dumps(clean), encoding="utf-8")
        accepted = v.inspect(source)
        if not accepted["contentMeetsDiagnosticChecks"] or accepted["admissionAuthorized"] or accepted["provenanceVerifiedByThisTool"]:
            raise ValueError("Synthetic result promoted")
        for path, replacement, expected in cases:
            source.write_text(json.dumps(replace(clean, path, replacement)), encoding="utf-8")
            try:
                v.inspect(source)
            except ValueError as error:
                if str(error) != expected:
                    raise
            else:
                raise ValueError("Corruption accepted")
            tested.append({"field": list(path), "reason": expected})
        for payload, reason in (('{"x":0,"x":1}', "DUPLICATE_JSON_FIELD"), ('{"x":NaN}', "NONFINITE_JSON")):
            source.write_text(payload, encoding="utf-8")
            try:
                v.inspect(source)
            except ValueError as error:
                if str(error) != reason:
                    raise
            else:
                raise ValueError("Invalid serialization accepted")
            tested.append({"field": ["serialization"], "reason": reason})
    return {"positiveSyntheticFixture": True, "rejectedNegativeCases": len(tested), "cases": tested,
            "verifierSha256": sha256(Path(v.__file__).read_bytes()).hexdigest(),
            "liveDiagnosticExecuted": False, "nativeExecutions": 0, "admissionAuthorized": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))