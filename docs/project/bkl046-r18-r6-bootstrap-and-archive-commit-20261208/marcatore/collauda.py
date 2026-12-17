from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
OPERATION = "b" * 32
RESERVATION = "fe07f35f-ab77-430a-87b7-a529f2187768"
LEAF = "operation-prefinal.zip"


def module(name):
    file = ROOT / "candidato" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, file)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = obj
    spec.loader.exec_module(obj)
    return obj


def proof_for(publisher, rows, storage):
    return dict(operation=OPERATION, reservation=publisher.reservation,
                directory=storage.identity_record(publisher.published_identity),
                records={leaf: dict(identity=storage.identity_record(publisher.published_members[leaf]),
                                     byteLength=row["byteLength"], sha256=row["sha256"])
                         for leaf, row in rows.items()})


def exercise(root, scenario, storage, guardian):
    files = storage.WindowsFiles()
    with files.directory(root) as handle:
        identity = files.identity(handle)
    case = dict(markerVisible=False, authorizedByCustody=False)
    lease = None
    reservation = RESERVATION
    if scenario == "normal":
        lease = guardian.Lease("BKL-051", OPERATION, state=root.parent / "isolated-state",
                               scanner=lambda: [], checked_release=True).acquire()
        reservation = lease.record["reservation"]
        lease.write_record(reservation + "-original.json", {"syntheticParent": True})
    holder = root / ("api-probe-" + OPERATION)
    archive = holder / LEAF

    def guard(phase):
        if scenario == "replace_stage" and phase == "before-rename":
            original = publisher.stage / LEAF
            old = original.with_suffix(".old")
            original.rename(old)
            original.write_bytes(old.read_bytes())
            assert old.stat().st_ino != original.stat().st_ino
            old.unlink()
        if scenario == "interrupted_after_rename" and phase == "after-rename":
            raise ValueError("INTERRUPTED_AFTER_RENAME")
        if scenario == "interrupted_before_commit" and phase == "before-commit":
            raise ValueError("INTERRUPTED_BEFORE_COMMIT")
        if phase == "before-commit":
            for access in (0x40000000, 0x10000):
                try:
                    competing = files.open(archive, access, 7, 0)
                except OSError as error:
                    assert error.winerror in {5,32}
                else:
                    files.close_handle(competing)
                    raise AssertionError("HELD_MEMBER_MUTABLE")
            case["memberWriteAndDeleteBlockedAtCommit"] = True
        if scenario == "lost_after_commit" and phase == "after-commit":
            raise ValueError("INTERRUPTED_AFTER_COMMIT")

    publisher = storage.ArchivePublication(files=files, root=root, root_identity=identity,
                                           operation=OPERATION, reservation=reservation, guard=guard)
    errors = {"replace_stage":"ARCHIVE_PUBLICATION_MEMBER_IDENTITY",
              "interrupted_after_rename":"INTERRUPTED_AFTER_RENAME",
              "interrupted_before_commit":"INTERRUPTED_BEFORE_COMMIT",
              "lost_after_commit":"INTERRUPTED_AFTER_COMMIT"}
    try:
        rows = publisher.publish(b"test archive data", b'{"scientificAcceptance":false}')
    except ValueError as exc:
        assert str(exc) == errors[scenario], str(exc)
        assert publisher.published_members is None
        case["error"] = str(exc)
    else:
        proof = proof_for(publisher, rows, storage)
        if scenario == "forged_marker":
            marker = holder / storage.ARCHIVE_COMMIT
            blob = json.loads(marker.read_bytes())
            blob["reservation"] = "ec07f35f-ab77-430a-87b7-a529f2187768"
            raw = (json.dumps(blob, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
            marker.write_bytes(raw)
            proof["records"][storage.ARCHIVE_COMMIT]["sha256"] = sha256(raw).hexdigest()
        if scenario == "marker_removed":
            (holder / storage.ARCHIVE_COMMIT).unlink()
        try:
            with guardian.archive_release_custody(root, identity, proof, OPERATION, reservation):
                case["authorizedByCustody"] = True
                if lease is not None:
                    lease.release_after_exit(0, archive_proof=proof)
                    raw = (lease.state / (reservation + "-released.json")).read_bytes()
                    assert json.loads(raw)["archiveProof"] == proof
                    assert not (lease.state / "active.json").exists()
                    case["isolatedReceiptBindsExactProof"] = True
        except RuntimeError as err:
            assert str(err) == {"forged_marker":"ARCHIVE_RELEASE_COMMIT_BINDING",
                                "marker_removed":"ARCHIVE_RELEASE_MEMBER_SET"}[scenario]
            case["error"] = str(err)
    if lease is not None:
        lease.close_handle()
    case["markerVisible"] = (holder / storage.ARCHIVE_COMMIT).is_file()
    case["directoryVisible"] = holder.is_dir()
    assert case["directoryVisible"]
    assert case["markerVisible"] == (scenario in {"normal","forged_marker","lost_after_commit"})
    assert case["authorizedByCustody"] == (scenario == "normal")
    return case


def main():
    storage = module("release_custody")
    guardian = module("coordinator")
    scenarios = ("normal","replace_stage","interrupted_after_rename","interrupted_before_commit",
                 "lost_after_commit","forged_marker","marker_removed")
    results = {}
    with tempfile.TemporaryDirectory(prefix="DSG-archive-commit-", dir=SCRATCH) as scratch:
        for scenario in scenarios:
            directory = Path(scratch) / scenario
            directory.mkdir()
            results[scenario] = exercise(directory, scenario, storage, guardian)
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(dict(schema="BKL046_R18_ARCHIVE_COMMIT_REPLICA_V1", results=results,
                       canonicalRegistryAccesses=0, nativeAdmissionRequested=False, pixInsightStarted=False),
                  out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()

