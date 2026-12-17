from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys


HERE = Path(__file__).parent
ACCESS = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
ORIGINALS = "d533ff794a6bd0e41b66ad0f05842c5c32923a168aa4598d734401c1b6fe486d"
WORKLOAD = "f963151570b3c79b5250dbf6f963e89810cf3fa8279bc69242f8f0411397cb63"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
ORIGINAL = "a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7"


def library(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    namespace = {"__file__": str(path), "__name__": "pjsr_fixture"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def rejects(call, expected):
    try:
        call()
    except (ValueError, FileNotFoundError) as error:
        assert (expected is None and isinstance(error, FileNotFoundError)) or str(error) == expected
    else:
        raise AssertionError(f"Expected {expected}")


def main(destination):
    auth = library(HERE / "r4_originals.py", ORIGINALS)
    access = library(HERE.parent / "BKL046-MARS-PJSR-commissioning-v375/r4_access.py", ACCESS)
    workload = library(HERE / "workload.py", WORKLOAD)
    assert not workload["CONTROL"].exists()
    reservation = auth["RESERVATION"]
    acquired, original, released = (reservation + "-" + tag + ".json" for tag in ("acquired", "original", "released"))
    shared = {
        **{role: dict.fromkeys(auth["DIR_RIGHTS"], 5) for role in auth["DIR_ROLES"]},
        **{role: dict.fromkeys(auth["FILE_RIGHTS"], 5) for role in ("host.lock", "active.json")},
    }
    policy = {"reservation": reservation, "registryDirectoryIdentity": auth["state_identity"](access["STATE"]),
              "activeSha256": ACTIVE, "acquiredSha256": ACTIVE, "originalSha256": ORIGINAL}
    # For the live canonical pass, read original bytes; simulate the access-check codes.
    read_only = {**access, "probe_matrix": lambda _: shared, "access_code": lambda *_: 5}
    retained = auth["provenance"](read_only, policy)
    assert retained["writeRightsDenied"] == 60 and retained["releaseAbsent"]
    cases = []
    with tempfile.TemporaryDirectory(prefix="r4-fixture-", dir=HERE) as name:
        state = Path(name)
        raw, witness = b'fixture acquisition', b'fixture original'
        (state / "active.json").write_bytes(raw)
        (state / acquired).write_bytes(raw)
        (state / original).write_bytes(witness)
        fake_policy = {**policy, "registryDirectoryIdentity": auth["state_identity"](state),
                       "activeSha256": sha256(raw).hexdigest(), "acquiredSha256": sha256(raw).hexdigest(),
                       "originalSha256": sha256(witness).hexdigest()}
        fixture = {**read_only, "STATE": state}
        calls = []

        def capture(path, mask):
            calls.append((path.name, mask))
            return 5

        good = auth["provenance"]({**fixture, "access_code": capture}, fake_policy)
        assert good["writeRightsDenied"] == 60
        assert set(calls) == {(record, mask) for record in (acquired, original) for mask in auth["FILE_RIGHTS"].values()}
        for name, mask, case in ((acquired, 4, "acquiredAppendAllowed"), (original, 262144, "originalWriteDacAllowed")):
            def fault(path, flag):
                return 0 if (path.name, flag) == (name, mask) else 5
            rejects(lambda: auth["provenance"]({**fixture, "access_code": fault}, fake_policy),
                    "PJSR_ORIGINALS_WRITE_RIGHTS")
            cases.append(case)
        malformed = deepcopy(shared)
        malformed["active.json"]["unknown"] = malformed["active.json"].pop("append")
        rejects(lambda: auth["provenance"]({**fixture, "probe_matrix": lambda _: malformed}, fake_policy),
                "PJSR_ORIGINALS_RIGHTS_SHAPE")
        (state / original).write_bytes(b'changed content')
        rejects(lambda: auth["provenance"](fixture, fake_policy), "PJSR_ORIGINALS_RECORD_PIN")
        (state / original).write_bytes(witness)
        (state / acquired).unlink()
        rejects(lambda: auth["provenance"](fixture, fake_policy), None)
        (state / acquired).write_bytes(raw)

        def release_after_initial_snapshot(path, mask):
            if not (state / released).exists():
                (state / released).write_bytes(b'fixture release')
            return 5

        rejects(lambda: auth["provenance"]({**fixture, "access_code": release_after_initial_snapshot}, fake_policy),
                "PJSR_ORIGINALS_RELEASE_PRESENT")
        (state / released).unlink()
        assert access["access_code"](state / original, 4) == 0
        rejects(lambda: auth["provenance"]({**fixture, "access_code": access["access_code"]}, fake_policy),
                "PJSR_ORIGINALS_WRITE_RIGHTS")
    cases.extend(("sameCountWrongMatrixKeys", "changedOriginal", "missingAcquisition",
                  "releaseAppearedAfterInitialSnapshot", "actualOrdinaryTokenOnFixture"))
    latest = auth["provenance"](read_only, policy)
    assert latest == retained
    rejects(lambda: workload["prepare"](workload["CONTROL"], workload["SERVICE_SID"], "0"*64),
            "PJSR_BOOTSTRAP_SERVICE_SCOPE")
    summary = {"schema": "BKL046_MARS_PJSR_ORIGINALS_FIXTURE_V1",
               "verifiedCanonical": retained["verifiedSha256"], "releaseAbsent": True,
               "canonicalChanges": False, "actualScmTokenTested": False, "effectivelyDeniedOnCanonicalProven": False,
               "simulatedRightsChecks": 60, "newDirectChecks": 14, "cases": cases,
               "admitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
