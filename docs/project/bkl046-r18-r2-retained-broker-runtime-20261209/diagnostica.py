"""Verify retained sharing semantics and read-only boot of the installed runtime."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).parent
AUTHORITY = "739068751b0cf538b2e8d2dd7b13c1aa4ed0466794270f152256933c99ae88cd"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def exercise(scope, work):
    payload = b"DSG-Shared BKL-046 sharing fixture\n"
    path = work / "fixture.bin"
    with path.open("xb") as writer:
        writer.write(payload)
    manifest = dict(files={"fixture.bin": dict(bytes=len(payload), sha256=sha256(payload).hexdigest())},
                    directories=[])
    passed = {}
    for desired in ("write", "delete"):
        access = {"write": 2, "delete": 0x10000}[desired]
        inside = None
        with scope["guard"](work, manifest) as verify:
            try:
                handle = scope["open_existing"](path, access, 7)
            except OSError as error:
                inside = error.winerror
            else:
                scope["close"](handle)
            if inside != 32:
                raise RuntimeError(f"Retained fixture did not refuse a competing {desired} handle: {inside}")
            verify()
        scope["close"](scope["open_existing"](path, access, 7))
        passed[desired] = dict(retainedWin32=inside, availableAfterClose=True)
    if path.read_bytes() != payload:
        raise ValueError("Fixture content changed")
    return passed


def access_result(scope, path, mask, directory):
    try:
        handle = scope["open_existing"](path, mask, 7, directory)
    except OSError as error:
        return error.winerror
    scope["close"](handle)
    return 0


def directory_fixture(scope, work):
    manifest = dict(files={}, directories=[])
    contenders = {"addFileHandle":2, "deleteHandle":0x10000}
    with scope["guard"](work, manifest) as verify:
        ongoing = {label:access_result(scope,work,mask,True) for label,mask in contenders.items()}
        if set(ongoing.values()) != {32}:
            raise ValueError("Held directory did not reject competing handles")
        with (work/"new-child.bin").open("xb") as item:
            item.write(b"Added by the test only")
        try:
            verify()
        except ValueError as error:
            if str(error) != "Runtime inventory changed":
                raise
        else:
            raise ValueError("Unexpected new child was not detected")
    released = {label:access_result(scope,work,mask,True) for label,mask in contenders.items()}
    if set(released.values()) != {0}:
        raise ValueError("Directory handles not available after release")
    return dict(concurrentHandleErrors=ongoing, afterRelease=released,
                childCreationByPathSucceeded=True, inventoryRejectedNewChild=True)


def installed_directory_boundary(scope, root, manifest):
    expected = (*reversed(root.parents[:-1]),root,*(root/name for name in manifest["directories"]))
    masks = {"addFile":2, "addDirectory":4, "delete":0x10000}
    for path in expected:
        for label, mask in masks.items():
            error = access_result(scope,path,mask,True)
            if error != 5:
                raise ValueError(f"Unexpected installed directory access for {label}: {error}")
    return dict(checked=len(expected), accessDeniedCodes=list(masks), expectedWin32=5)

def main(output):
    plan = json.loads(pinned(ROOT/"protocollo.json", AUTHORITY))
    helper = ROOT/"custodia.py"
    scope = dict(__file__=str(helper), __name__="runtime_custody_test")
    exec(compile(pinned(helper, plan["custodySource"]), str(helper), "exec"), scope)
    manifest = scope["installed_manifest"]()
    root = scope["INSTALLED"]
    with tempfile.TemporaryDirectory(prefix="bkl046-runtime-sharing-") as tmp:
        work = Path(tmp).resolve(strict=True)
        file_tree, directory_tree = work/"files", work/"directory"
        file_tree.mkdir()
        directory_tree.mkdir()
        fixture = exercise(scope, file_tree)
        directories = directory_fixture(scope, directory_tree)
    directory_access = installed_directory_boundary(scope, root, manifest)
    with scope["guard"](root, manifest) as verify:
        child = subprocess.run([str(root/"python.exe"), "-I", "-S", "-B", "-c",
                                "import json,ctypes,hashlib; print('RETAINED_RUNTIME_OK')"],
                               check=True, capture_output=True, timeout=12, cwd=root)
        if child.stdout.strip() != b"RETAINED_RUNTIME_OK" or child.stderr:
            raise ValueError("Ordinary child runtime did not emit the agreed marker")
        verify()
    result = dict(schema=plan["schema"], protocolSha256=AUTHORITY, fixture=fixture,
                  directoryFixture=directories, installedDirectoryAccess=directory_access,
                  runtimeFiles=len(manifest["files"]), runtimeDirectories=1+len(manifest["directories"]),
                  marker="RETAINED_RUNTIME_OK", ordinaryExit=child.returncode,
                  runtimeBeforeAfterMatched=True, elevatedBrokerTested=False,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
