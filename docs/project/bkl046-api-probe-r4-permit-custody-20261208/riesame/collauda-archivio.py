"""Check whether the existing post-exit snapshot requires the released permit."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import types
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "h002_fresh_header_owned_operation_failure_candidate_h_v1":
        "e2773a96326a128a190a373af1400755506e8f93e5fff48261b3f62bedb34716",
    "h002_fresh_header_owned_resource_io_candidate_h_v1":
        "3b8d354d06d56e4bc97a677917da61ef492e331427f9d938afdc71086637522c",
    "h002_fresh_header_complete_operation_archive_h_v2":
        "964da585d509d04fc15f81d581d29165ca3ff6f9869152991feb168271a99319",
}
LEAF = "native-effects-permit.bin"


def load(device):
    for name, pin in SOURCES.items():
        path = ROOT / "banco-archivio" / (name + ".py")
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == pin
        module = types.ModuleType(name)
        sys.modules[name] = module
        exec(compile(raw, str(path), "exec"), module.__dict__)
    # Redirect the reviewed reader/snapshot's volume to the isolated NTFS lab.
    module.DEVICE = device
    return module


def main(scratch, output):
    assert scratch.drive == "O:" and scratch.is_dir()
    results = {}
    module = load(scratch.stat().st_dev)
    original = bytes(range(32))
    substitute = bytes(reversed(range(32)))
    with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-audit-permit-") as work:
        for mode in ("original", "absent", "substituted"):
            operation = Path(work) / mode
            operation.mkdir()
            (operation / "entry.js").write_text("/* fixture, not executable */", encoding="ascii")
            permit = operation / LEAF
            permit.write_bytes(original)
            if mode != "original":
                permit.unlink()
            if mode == "substituted":
                with permit.open("xb") as file:
                    file.write(substitute)
            proof = module.snapshot(operation, {}, {})
            archive = Path(proof["capsule"]) / "operation-prefinal.zip"
            with ZipFile(archive) as zip_file:
                leaf = "operation/" + LEAF
                present = leaf in zip_file.namelist()
                actual = zip_file.read(leaf) if present else None
            expected = {"original":original, "absent":None, "substituted":substitute}
            assert proof["allRecoveredBytesIdentical"] and actual == expected[mode]
            results[mode] = dict(snapshotAccepted=True, permitPresent=present,
                                 originalPermitPreserved=actual == original)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_POSTEXIT_PERMIT_ROSTER_AUDIT_V1",
                   "cases":results, "scope":"original snapshot body, isolated NTFS and synthetic permit",
                   "nativePjsrRuntimeTested":False,"pixInsightStarted":False}, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
