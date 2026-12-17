"""Exercise the exact candidate provider on temporary DSG-Shared NTFS paths."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
from io import BytesIO
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
OPERATION = "b" * 32


def load(name, file):
    full_name = "replica." + name
    module = types.ModuleType(full_name)
    module.__file__ = str(file)
    sys.modules[full_name] = module
    exec(compile(file.read_bytes(), str(file), "exec"), module.__dict__)
    return module


def write(path, data, **kwargs):
    with path.open("xb") as file:
        assert file.write(data) == len(data)
        file.flush()
        os.fsync(file.fileno())


def read(path, root, *, limit):
    path = Path(path)
    assert path.parent == root and not path.lstat().st_file_attributes & 0x400
    with path.open("rb") as file:
        data = file.read(limit + 1)
    if len(data) > limit:
        raise ValueError("REPLICA_READ_LIMIT")
    return data


def run(folder, mode, provider, storage):
    archive = folder / "archive"
    archive.mkdir()
    target = archive / ("api-probe-" + OPERATION)
    stage = archive / (".api-probe-" + OPERATION + ".pending")
    capsule = folder / "capsule"
    capsule.mkdir()
    zipped = capsule / "operation-prefinal.zip"
    payload = BytesIO()
    with ZipFile(payload, "w") as file:
        file.writestr(ZipInfo("operation/native-effects-permit.bin"), bytes(range(32)))
    data = payload.getvalue()
    write(zipped, data)
    fingerprint = hashlib.sha256(data).hexdigest()
    proof = dict(capsule=str(capsule), zipSha256=fingerprint, zipBytes=len(data))
    phases = []
    calls = []

    def substitute(path):
        original = path.with_suffix(".original")
        path.rename(original)
        path.write_bytes(original.read_bytes())
        assert path.stat().st_ino != original.stat().st_ino
        original.unlink()

    def guard(phase, _):
        if mode == "replace_stage" and phase.endswith("before-rename"):
            substitute(stage / "operation-prefinal.zip")
        if mode == "replace_promoted" and phase.endswith("after-rename"):
            substitute(target / "operation-prefinal.zip")
        phases.append(phase)
        if mode == "before_rename" and phase.endswith("before-rename"):
            raise ValueError("REPLICA_ARCHIVE_GUARD")
        if mode == "after_rename" and phase.endswith("after-rename"):
            raise ValueError("REPLICA_ARCHIVE_GUARD")

    def snapshot(*args, verify_original_exit):
        verify_original_exit()
        if mode == "zip_changed":
            zipped.write_bytes(data + b"!")
        return proof

    def extinct():
        assert witness.poll() == 0

    def finalize():
        return subject.finalize_after_exit(None, None, {}, None, None, {"exitCode": 0})

    observed_error = None
    with subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", "pass"]) as witness:
        assert witness.wait(timeout=10) == 0
        # The fixture supplies the reviewed snapshot boundary, scope guard and
        # original exit. The actual provider methods, publisher and NTFS custody run.
        subject = provider.ProbeProviders.__new__(provider.ProbeProviders)
        for key, value in dict(
            _scope={"operationRef": OPERATION}, preparation=None, classification={},
            ui_review=None, verify_scope=guard, _exit_zero=extinct, _source_rows=[],
            archive_binding=storage.ArchiveDirectoryBinding.capture(archive, archive.stat().st_dev),
            evidence=types.SimpleNamespace(read_regular=read),
            primitives=types.SimpleNamespace(exports={"write_exclusive": write}),
            store=types.SimpleNamespace(snapshot_after_exit_once=snapshot,
                create_once=lambda leaf, raw: write(capsule / leaf, raw),
                verify_retained=lambda value: None), failure_set=False, secondary_errors=[],
            permanent_records=None, permanent_binding=None, final_result=None,
            _archive_release_proof=None, _archive_reservation="fe07f35f-ab77-430a-87b7-a529f2187768",
       ) .items():
            setattr(subject, key, value)
        if mode == "collision":
            target.mkdir()
            write(target / "already-here.txt", b"original")

        try:
            final = finalize()
            assert mode in {"normal", "accounting_changed", "folder_replaced", "extra_member", "replace_late", "hardlink_late"}
            assert final["permanentArchive"]["sha256"] == fingerprint
            assert not stage.exists()
            if mode == "accounting_changed":
                accounting = target / "postexit-accounting.json"
                accounting.write_bytes(accounting.read_bytes().replace(b"false", b"true ", 1))
            if mode == "folder_replaced":
                original = archive / "original"
                target.rename(original)
                shutil.copytree(original, target)
            if mode == "extra_member":
                write(target / "unexpected.json", b"{}")
            if mode == "replace_late":
                substitute(target / "postexit-accounting.json")
            if mode == "hardlink_late":
                os.link(target / "postexit-accounting.json", folder / "second-link.json")
            subject.release_files(None, final)
            proof = subject.archive_release_proof()
            assert proof["records"]["operation-prefinal.zip"]["identity"][1] == (
                subject._permanent_member_ids["operation-prefinal.zip"][1].hex()
            )
            calls.append("RELEASE_ELIGIBLE")
        except (ValueError, FileExistsError) as error:
            observed_error = str(error)

    expected = {
        "normal": None, "accounting_changed": "PERMANENT_ARCHIVE_CHANGED",
        "folder_replaced": "ARCHIVE_HELD_IDENTITY_MISMATCH",
        "extra_member": "PERMANENT_ARCHIVE_MEMBER_SET", "zip_changed": "PREFINAL_ARCHIVE_CHANGED",
        "collision": "ARCHIVE_OPERATION_ALREADY_EXISTS", "before_rename": "REPLICA_ARCHIVE_GUARD",
        "after_rename": "REPLICA_ARCHIVE_GUARD", "replace_stage": "ARCHIVE_PUBLICATION_MEMBER_IDENTITY",
        "replace_promoted": "ARCHIVE_PUBLICATION_MEMBER_IDENTITY",
        "replace_late": "PERMANENT_ARCHIVE_MEMBER_IDENTITY", "hardlink_late": "PERMANENT_ARCHIVE_MEMBER_METADATA",
    }[mode]
    assert (expected in observed_error if expected else observed_error is None), (mode, observed_error)
    assert (not subject.failure_set) is (mode == "normal")
    assert len(calls) == (1 if mode == "normal" else 0)
    if mode in {"normal", "after_rename", "folder_replaced"}:
        assert {file.name for file in target.iterdir()} == {"operation-prefinal.zip", "postexit-accounting.json"}
        assert json.loads((target / "postexit-accounting.json").read_bytes())["permanentArchive"]["sha256"] == fingerprint
    if mode == "collision":
        assert (target / "already-here.txt").read_bytes() == b"original" and not stage.exists()
    if mode == "before_rename":
        assert not target.exists() and len(list(stage.iterdir())) == 2
    if mode == "zip_changed":
        assert not target.exists() and not stage.exists()
    if mode == "after_rename":
        assert subject.final_result is None and not stage.exists()
    return dict(result=observed_error or calls[0], archiveVisible=target.exists(),
                stagingVisible=stage.exists(), releaseEligible=bool(calls))


def main():
    assert os.environ["COMPUTERNAME"].upper() == "DSG-SHARED" and SCRATCH.exists()
    sys.modules["replica"] = types.ModuleType("replica")
    storage = load("probe_storage_custody", ROOT / "candidato/probe_storage_custody.py")
    load("release_custody", ROOT / "candidato/release_custody.py")
    load("launch_custody", ROOT / "candidato/launch_custody.py")
    provider = load("probe_providers", ROOT / "candidato/probe_providers.py")
    modes = ("normal", "accounting_changed", "folder_replaced", "extra_member",
             "zip_changed", "collision", "before_rename", "after_rename",
             "replace_stage", "replace_promoted", "replace_late", "hardlink_late")
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="DSG-probe-publication-") as work:
        cases = {}
        for mode in modes:
            folder = Path(work) / mode
            folder.mkdir()
            cases[mode] = run(folder, mode, provider, storage)
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(dict(schema="BKL046_R17_ARCHIVE_MEMBER_IDENTITY_V1", cases=cases,
                       canonicalRegistryAccesses=0, formalReleasePerformed=False, pixInsightStarted=False),
                  file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
