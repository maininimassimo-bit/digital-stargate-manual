from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys


HERE = Path(__file__).parent
ROOT = HERE.parent
WORKLOAD = "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5"
ACCESS = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
SOURCES = {
    "service/workload.py": (HERE / "workload.py", WORKLOAD),
    "service/bootstrap.cjs": (ROOT / "BKL046-MARS-PJSR-chiave-iniziale-v414/bootstrap.cjs",
                              "b5502e9b3506488ed86812df6700b33265a2ff57b42b28365e0895be5860cd05"),
    "service/pubblica-esclusivo.py": (ROOT / "BKL046-MARS-PJSR-chiave-iniziale-v414/pubblica-esclusivo.py",
                                      "30c51890429b88366d4931ba78a568e14f4afbf6d4b13a2941e862312f74cf3b"),
    "service/r4_access.py": (ROOT / "BKL046-MARS-PJSR-commissioning-v375/r4_access.py", ACCESS),
    "service/host_servizio.py": (ROOT / "BKL046-MARS-PJSR-SCM-sorgenti-v413/payload/service/host_servizio.py",
                                 "428da7aa972aa7ee5412e87b0fd447f6b4f94a4e109bc81c9e1018e11ee361a1"),
}


def read(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    return raw


def import_pinned(path, pin):
    lib = {"__file__": str(path), "__name__": "pjsr_fixture"}
    exec(compile(read(path, pin), str(path), "exec"), lib)
    return lib


def rejects(fn, expected):
    try:
        fn()
    except ValueError as exc:
        assert str(exc) == expected
    else:
        raise AssertionError(f"Expected {expected}")


def main(destination):
    for path, pin in SOURCES.values():
        read(path, pin)
    workload = import_pinned(HERE / "workload.py", WORKLOAD)
    access = import_pinned(*SOURCES["service/r4_access.py"])
    sid, admins, system = (workload[key] for key in ("SERVICE_SID", "ADMINS", "SYSTEM"))
    root = workload["CONTROL"]
    assert not root.exists()
    verify_acl = workload["verify_acl"]

    def protected(flags, owner, is_protected):
        return {"owner": owner, "protected": is_protected,
                "entries": sorted(((admins, flags, 0x1f01ff), (system, flags, 0x1f01ff), (sid, flags, 0x1301bf)))}

    folder, file = protected(3, admins, True), protected(16, sid, False)
    verify_acl(folder, True)
    verify_acl(file, False)
    cases = []
    for label, bad, directory in (
        ("wrongOwner", {**folder, "owner": sid}, True),
        ("unprotectedDirectory", {**folder, "protected": False}, True),
        ("extraReader", {**folder, "entries": sorted([*folder["entries"], ("S-1-5-32-545", 3, 0x1200a9)])}, True),
        ("wrongInheritedFlags", {**file, "entries": folder["entries"]}, False),
        ("additionalDaclRight", {**folder, "entries": sorted((a, b, 0x1f01ff if a == sid else c)
                                                             for a, b, c in folder["entries"])}, True)
    ):
        rejects(lambda: verify_acl(bad, directory), "PJSR_BOOTSTRAP_ACL_SCOPE")
        cases.append(label)

    with tempfile.TemporaryDirectory(prefix="acl-fixture-", dir=HERE) as name:
        ordinary = Path(name)
        with workload["hold"](ordinary, True) as handle:
            view = workload["descriptor"](handle, access["sid_text"])
            rejects(lambda: verify_acl(view, True), "PJSR_BOOTSTRAP_ACL_SCOPE")
            try:
                ordinary.rename(ordinary.with_name(ordinary.name + "-renamed"))
            except OSError as exc:
                assert exc.winerror == 32
            else:
                ordinary.with_name(ordinary.name + "-renamed").rename(ordinary)
                raise AssertionError("The live directory handle should deny rename")
    cases.extend(("actualOrdinaryAcl", "heldDirectoryRename"))

    state = access["STATE"]
    active_file = state/"active.json"
    real_pin = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    read(active_file, real_pin)
    facts = state.stat()
    identity = ":".join(map(str, (facts.st_dev, facts.st_ino, facts.st_birthtime_ns)))
    policy = {"registryDirectoryIdentity": identity, "activeSha256": real_pin}
    matrices = {key: dict.fromkeys((f"v{i}" for i in range(total)), 5) for key, total in
                (("state", 8), ("coordinatorRoot", 8), ("projectRoot", 8), ("volumeRoot", 8),
                 ("host.lock", 7), ("active.json", 7))}
    registry = {**access, "probe_matrix": lambda: matrices}
    workload["verify_registry"](registry, policy)
    changed = deepcopy(matrices)
    changed["state"]["v0"] = 0
    rejects(lambda: workload["verify_registry"]({**registry, "probe_matrix": lambda: changed}, policy),
            "PJSR_BOOTSTRAP_R4_RIGHTS")
    missing = deepcopy(matrices)
    del missing["active.json"]
    rejects(lambda: workload["verify_registry"]({**registry, "probe_matrix": lambda: missing}, policy),
            "PJSR_BOOTSTRAP_R4_RIGHTS")
    rejects(lambda: workload["verify_registry"](registry, {**policy, "activeSha256": "0"*64}),
            "PJSR_BOOTSTRAP_R4_STATE")
    rejects(lambda: workload["prepare"](root, sid, "0"*64), "PJSR_BOOTSTRAP_SERVICE_SCOPE")
    read(active_file, real_pin)
    cases.extend(("writeAllowed", "probeIncomplete", "differentR4Record", "outsideService"))
    report = {"schema": "BKL046_MARS_PJSR_BOOTSTRAP_SCM_PREFLIGHT_V1",
              "sources": {name: pin for name, (_, pin) in SOURCES.items()},
              "liveReadOnlySecurityDescriptor": True, "canonicalR4ReadbackSha256": real_pin,
              "rejected": cases, "positiveAclMatrixFixtures": 2, "modelledR4AccessMatrix": True,
              "actualScmTokenTested": False, "privilegesChanged": False,
              "bootstrapKeyGenerated": False, "admitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
