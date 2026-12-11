from hashlib import sha256
from pathlib import Path
import json
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
OPERATION = "b" * 32
sys.path.insert(0, str(ROOT))
from candidato import coordinator, release_custody as archive, riconcilia_archivio as reader

SCENARIOS = {
    "released": "VERIFIED_RELEASE",
    "marker_removed": "PRESERVE_UNCERTAIN",
    "marker_without_receipt": "PRESERVE_MARKER_WITHOUT_RECEIPT",
    "commit_absent": "PRESERVE_UNCOMMITTED",
    "archive_absent": "PRESERVE_ARCHIVE_ABSENT",
    "receipt_but_active": "PRESERVE_ACTIVE",
    "lock_busy": "PRESERVE_UNCERTAIN",
    "later_reservation": "VERIFIED_RELEASE",
    "lock_replaced": "PRESERVE_UNCERTAIN",
    "original_replaced": "PRESERVE_UNCERTAIN",
    "wrong_registry": "PRESERVE_UNCERTAIN",
}


def directory_id(files,path):
    with files.directory(path) as handle:
        return files.identity(handle)


def replace_same_bytes(path):
    previous=path.with_suffix(".before")
    path.rename(previous)
    path.write_bytes(previous.read_bytes())
    assert path.stat().st_ino!=previous.stat().st_ino
    previous.unlink()


def run(root, scenario):
    state = root/"state"
    permanent = root/"archive"
    state.mkdir()
    permanent.mkdir()
    (state/"host.lock").touch(exist_ok=False)
    files = archive.WindowsFiles()
    with files.directory(permanent) as handle:
        identity = files.identity(handle)
    state_ids=tuple(directory_id(files,p) for p in (*reversed(state.parents),state))
    with files.reader(state/"host.lock") as (handle,_):
        lock_id=files.identity(handle)
    owns = scenario in {"released","marker_removed","receipt_but_active","lock_busy","later_reservation",
                        "lock_replaced","original_replaced","wrong_registry"}
    lease = coordinator.Lease("BKL-051", OPERATION, state=state, scanner=lambda: [],
                              checked_release=True)
    reservation = lease.record["reservation"]
    if owns:
        lease.acquire()
        lease.write_record(reservation+"-original.json", {"pid": 42, "callerPid": 41, "creationFiletime": 134398481352154997})
    writer = archive.ArchivePublication(files=files, root=permanent, root_identity=identity,
                                        operation=OPERATION, reservation=reservation, guard=lambda _: None)
    if scenario != "archive_absent":
        records = writer.publish(b"fixture archive", b'{"fixture":true}')
        proof = dict(operation=OPERATION, reservation=reservation,
                     directory=archive.identity_record(writer.published_identity),
                     records={leaf: dict(identity=archive.identity_record(writer.published_members[leaf]),
                                         sha256=row["sha256"], byteLength=row["byteLength"])
                              for leaf,row in records.items()})
        if scenario in {"released","marker_removed","receipt_but_active","later_reservation",
                        "lock_replaced","original_replaced","wrong_registry"}:
            checks = 0

            def before_commit():
                nonlocal checks
                checks += 1
                if checks==2 and scenario=="receipt_but_active":
                    raise TimeoutError("FIXTURE_EXPIRED")
            try:
                with coordinator.archive_release_custody(permanent, identity, proof, OPERATION, reservation):
                    lease.release_after_exit(0, execution_check=before_commit, archive_proof=proof)
            except TimeoutError:
                assert scenario=="receipt_but_active"
            if scenario=="later_reservation":
                next_lease=coordinator.Lease("BKL-046", "fixture-next", state=state, scanner=lambda: [],
                                             checked_release=True).acquire()
                next_lease.close_handle()
        if scenario in {"marker_removed", "commit_absent"}:
            (writer.target/coordinator.ARCHIVE_COMMIT).unlink()
    if scenario!="lock_busy":
        lease.close_handle()

    if scenario=="lock_replaced":
        replace_same_bytes(state/"host.lock")
    if scenario=="original_replaced":
        replace_same_bytes(state/(reservation+"-original.json"))
    if scenario=="wrong_registry":
        replacement=root/"other-state"
        shutil.copytree(state,replacement)
        state=replacement

    def contents():
        return {p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest()
                for p in root.rglob("*") if p.is_file() and p.name!="host.lock"}

    try:
        before=contents()
        observed=reader.classify(state, permanent, identity, OPERATION, reservation, state_ids=state_ids,lock_id=lock_id)
        assert observed==SCENARIOS[scenario], (scenario,observed)
        assert contents()==before
        return observed
    finally:
        lease.close_handle()


def main():
    report={}
    with tempfile.TemporaryDirectory(prefix="DSG-r7-observation-", dir=SCRATCH) as scratch:
        for scenario in SCENARIOS:
            root=Path(scratch)/scenario
            root.mkdir()
            report[scenario]=run(root,scenario)
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(dict(schema="BKL046_R18_PINNED_READONLY_RECONCILIATION_V2", cases=report,
                       canonicalRegistryAccesses=0, canonicalRecordsWritten=0, pixInsightStarted=False),
                  out, indent=2)
        out.write("\n")


if __name__=="__main__":
    main()

