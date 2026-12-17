from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys


HERE = Path(__file__).parent
ROOT = HERE.parent
PIN = "43f7aeb7d200fac8d2310f0754576bcad22f0a75d28abcd48b10070ee65f7952"


def load(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected
    namespace = {"__file__": str(path), "__name__": "pjsr_seal_fixture"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def rejects(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(f"Expected {reason}")


def main(destination):
    candidate = load(HERE/"sigillo.py", PIN)
    state = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    before = state.read_bytes()
    digest = sha256(before).hexdigest()
    assert digest == "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    acl = load(ROOT/"BKL046-MARS-PJSR-SCM-bootstrap-v415/workload.py", candidate["ACL_PIN"])
    access = load(ROOT/"BKL046-MARS-PJSR-commissioning-v375/r4_access.py", candidate["ACCESS_PIN"])
    receipt = load(ROOT/"BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", candidate["RC_PIN"])
    admins, service, system = (candidate[key] for key in ("ADMINS", "SERVICE", "SYSTEM"))
    validator = candidate["acl_required"]

    def model(flags):
        return {"owner": admins, "protected": True, "entries":
                sorted(((admins, flags, 0x1f01ff), (system, flags, 0x1f01ff), (service, flags, 0x1200a9)))}

    folder_acl, file_acl = model(3), model(0)
    validator(folder_acl, True)
    validator(file_acl, False)
    cases = []
    for label, variant, is_directory in (
        ("serviceOwner", {**file_acl, "owner": service}, False),
        ("inheritedFileAcl", {**file_acl, "protected": False}, False),
        ("usersExtraRead", {**folder_acl, "entries": sorted([*folder_acl["entries"], ("S-1-5-32-545", 3, 0x1200a9)])}, True),
        ("serviceModify", {**file_acl, "entries": sorted((sid, fl, 0x1301bf if sid == service else mask)
                                                        for sid, fl, mask in file_acl["entries"])}, False),
    ):
        rejects(lambda: validator(variant, is_directory), "PJSR_SEAL_ACL_SCOPE")
        cases.append(label)

    with tempfile.TemporaryDirectory(prefix="seal-fixture-", dir=HERE) as name:
        folder = Path(name)
        file = folder/"bootstrap.dpapi.json"
        raw = receipt["encode"]({"schema": "BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1", "serviceSid": service,
                                 "publicSha256": "a"*64, "fixture": "synthetic"})
        file.write_bytes(raw)
        with candidate["freeze_file"](file, acl) as handle:
            view = acl["descriptor"](handle, access["sid_text"])
            rejects(lambda: validator(view, False), "PJSR_SEAL_ACL_SCOPE")
            assert access["access_code"](file, 2) == 32
        assert access["access_code"](file, 2) == 0
        paths = (file, folder, folder.parent, folder.parent.parent)
        tests = candidate["rights"]
        assert tests(lambda _, mask: 0 if mask == 1 else 5, *paths) == 17
        for label, path, mask, code, error in (
            ("deleteChildOnAncestor", folder.parent, 64, 0, "PJSR_SEAL_EFFECTIVE_WRITE"),
            ("deleteChildOnControlParent", folder.parent.parent, 64, 0, "PJSR_SEAL_EFFECTIVE_WRITE"),
            ("writeDacOnBundle", file, 262144, 0, "PJSR_SEAL_EFFECTIVE_WRITE"),
            ("shareViolationNotAclDenial", file, 2, 32, "PJSR_SEAL_EFFECTIVE_WRITE"),
            ("missingServiceRead", file, 1, 5, "PJSR_SEAL_READ_RIGHTS"),
        ):
            def probe(candidate_path, candidate_mask):
                if (candidate_path, candidate_mask) == (path, mask):
                    return code
                return 0 if candidate_mask == 1 else 5
            rejects(lambda: tests(probe, *paths), error)
            cases.append(label)
        rejects(lambda: tests(access["access_code"], *paths), "PJSR_SEAL_EFFECTIVE_WRITE")
        cases.append("ordinaryTokenCanModifyFixture")

        process = {"pid": 42, "session": 0, "bootId": 1, "sequence": "10", "createdFiletime": "123"}
        attempt = {"attempt": "b"*32, "workerPolicySha256": "c"*64, "bootId": 1}
        scm = {"service": receipt["SERVICE"], "process": process, "state": "Stopped", "exitCode": 0, "serviceExit": 0}
        r4 = {"reservation": "fixture", "releaseAbsent": True, "writeRightsDenied": 60,
              "verifiedSha256": {name: digest for name in ("active.json", "fixture-acquired.json", "fixture-original.json")}}
        child = {"created": True, "bundleSha256": sha256(raw).hexdigest(), "publicSha256": "a"*64}
        terminal = receipt["create"](attempt["attempt"], attempt["workerPolicySha256"], process, child, r4)
        verify = receipt["verify"]
        assert candidate["attest"](raw, terminal, attempt, scm, r4, verify)["bundleSha256"] == child["bundleSha256"]
        alter = json.loads(raw)
        alter["fixture"] = "modified"
        rejects(lambda: candidate["attest"](receipt["encode"](alter), terminal, attempt, scm, r4, verify),
                "PJSR_RECEIPT_READBACK_DRIFT")
        rejects(lambda: candidate["attest"](raw, terminal, attempt, {**scm, "exitCode": 1}, r4, verify),
                "PJSR_RECEIPT_SCM_RESULT")
        cases.extend(("bundleAfterSealDrift", "failedScmExit"))
    assert state.read_bytes() == before and not candidate["CONTROL"].exists()
    report = {"schema": "BKL046_MARS_PJSR_SEALED_CUSTODY_FIXTURE_V1",
              "actualNtfsReadShareTested": True, "rightsMatrixSize": 17,
              "actualOrdinaryTokenNegative": True, "permissionsChanged": False,
              "scmAndSealedAclPositiveSimulated": True, "serviceTokenTested": False,
              "rejected": cases, "canonicalChanges": False, "admitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
