from contextlib import contextmanager
import ast
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import secrets
import sys
import tempfile
from types import SimpleNamespace
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
LEAF = "native-effects-permit.bin"
TOKEN = bytes(range(32))


def load_exact(path):
    box = {"__name__": "fixture", "__file__": str(path)}
    exec(compile(path.read_bytes(), str(path), "exec"), box)
    return SimpleNamespace(**box)


def check_update(scratch, baseline, review):
    evidence = load_exact(baseline / "probe_evidence.py")
    windows = load_exact(baseline / "release_custody.py")
    archive_test = load_exact(review / "collauda-archivio.py")
    archive = archive_test.load(scratch.stat().st_dev)

    path = ROOT / "innesto" / "probe_parent_factory.py"
    tree = ast.parse(path.read_bytes())
    wanted = {"KERNEL", "api", "write_file", "flush_file", "invalid", "RenameHeader",
              "rename_without_replace", "PermitEvidenceStore", "permit_directory", "publish_effects"}
    nodes = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id in wanted:
            nodes.append(node)
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in wanted:
            nodes.append(node)
    assert len(nodes) == len(wanted)

    def need(ok, reason):
        if not ok:
            raise ValueError(reason)

    ns = dict(globals(), WindowsFiles=windows.WindowsFiles, probe_evidence=evidence,
              probe_entry=SimpleNamespace(FINAL=LEAF), need=need)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), ns)
    publish = ns["publish_effects"]
    store_type = ns["PermitEvidenceStore"]

    def refuse(test, error_type, message=None):
        try:
            test()
        except error_type as error:
            if message is not None:
                assert message in str(error), repr(error)
            return error
        raise AssertionError("Unexpected success")

    results = {}
    files = windows.WindowsFiles()
    with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-permit-custody-") as temp:
        work = Path(temp)
        evidence.ProbeEvidenceStore.claim_once.__globals__["W"] = work

        def create(name):
            root = work / name
            root.mkdir()
            with files.directory(root) as directory:
                identity = files.identity(directory)
            return root, identity

        for case in ("original", "absent", "substituted", "same_bytes_replacement", "after_retention"):
            primitives = SimpleNamespace(exports={"write_exclusive": archive.write_exclusive},
                                         assert_current=lambda: True)
            tools = SimpleNamespace(read_regular=archive.read_regular, snapshot=archive.snapshot,
                                    assert_current=lambda: True)
            store = store_type(primitives, tools, lambda: None)
            operation_ref = f"{len(results) + 1:032x}"
            root = work / operation_ref
            store.claim_once(root.as_posix(), {"operationRef": operation_ref})
            identity = publish(root, TOKEN, lambda: True, store.permit_root_identity)
            store.adopt_permit(identity, TOKEN)
            row = dict(path=(root / LEAF).as_posix(), **evidence.pin(TOKEN))
            if case in {"original", "after_retention"}:
                retained = store.retain_once([row])
                if case == "original":
                    proof = store.snapshot_after_exit_once(retained, {}, {}, verify_original_exit=lambda: None)
                    assert proof["allRecoveredBytesIdentical"] is True
                    results[case] = "ARCHIVED"
                else:
                    (root / LEAF).unlink()
                    refuse(lambda: store.snapshot_after_exit_once(
                        retained, {}, {}, verify_original_exit=lambda: None), OSError)
                    results[case] = "REFUSED"
            else:
                (root / LEAF).rename(root / "old.bin")
                if case != "absent":
                    (root / LEAF).write_bytes(TOKEN if case == "same_bytes_replacement" else b"x" * 32)
                refuse(lambda: store.retain_once([row]), (OSError, ValueError))
                results[case] = "REFUSED"

        root, identity = create("replacement")
        root.rename(work / "former")
        root.mkdir()
        refuse(lambda: publish(root, TOKEN, lambda: True, identity), ValueError, "PERMIT_PREPARED_DIRECTORY")
        assert not list(root.iterdir())
        results["directory_replacement"] = "REFUSED"

        root, identity = create("collision")
        (root / LEAF).write_bytes(b"untouched")
        refuse(lambda: publish(root, TOKEN, lambda: True, identity), OSError)
        assert sorted(p.name for p in root.iterdir()) == [LEAF]
        assert (root / LEAF).read_bytes() == b"untouched"
        results["collision"] = "REFUSED_ORIGINAL_KEPT"

        def fail_second_check():
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("CUSTODIAN_EXITED")
            return True

        root, identity = create("close-error")
        calls = 0

        def files_with_close_error():
            instance = windows.WindowsFiles()
            close = instance.close_handle

            def close_and_report_error(handle):
                assert close(handle)
                c.set_last_error(5)
                return False

            # Directory/reader ownership still uses the real API. Only the
            # publisher's explicit stage close returns the injected error.
            instance.directory = windows.WindowsFiles().directory
            instance.close_handle = close_and_report_error
            return instance

        ns["WindowsFiles"] = files_with_close_error
        failure = refuse(lambda: publish(root, TOKEN, fail_second_check, identity),
                         RuntimeError, "CUSTODIAN_EXITED")
        assert failure.__notes__ and "PERMIT_STAGE_CLOSE" in failure.__notes__[0]
        assert not list(root.iterdir())
        results["primary_error"] = "CUSTODY_PRIMARY_CLOSE_RECORDED"

        root, identity = create("close-after-rename-error")
        failure = refuse(lambda: publish(root, TOKEN, lambda: True, identity), OSError)
        assert failure.__notes__ == ["PERMIT_STAGE_CLOSE"]
        assert sorted(p.name for p in root.iterdir()) == [LEAF]
        assert (root / LEAF).read_bytes() == TOKEN
        results["close_after_rename_error"] = "FINAL_PRESERVED_ERROR_PROPAGATED"

    return {"cases": results, "scope": "exact factory functions, isolated NTFS and pinned-source archive code",
            "pixInsightStarted": False, "admissionRequested": False,
            "factorySha256": sha256(path.read_bytes()).hexdigest()}


if __name__ == "__main__":
    scratch, baseline, review, report = map(Path, sys.argv[1:])
    result = check_update(scratch, baseline, review)
    with report.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, sort_keys=True)
        file.write("\n")
    print(json.dumps(result, sort_keys=True))
