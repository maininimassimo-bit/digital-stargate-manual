"""Hold the exact runtime and reviewed fixture files through the R18 verifier run."""
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

MANIFEST = "c8a2ab05a96dc62fc51630be437a715b0a8cd20a22eefbc599a0cfbacc65246b"
ROOT = Path(r"C:\Program Files\DSG-MARS-v12-Signer")
WINSYS = r"C:\Windows"
FILE_READER = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
FILE_READER_SHA = "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"
BASE = Path("O:/BKL046-API-probe-R4-Attestazioni-Journal-R18-20261208")
FIXTURE_FILES = {
    "autorita.cjs": "8051e55e18e7a66e7cb4e4c10c9d5ce4f3f5bbdb21c040cd483dee4c41912d3a",
    "collauda.cjs": "c421555c19e6eb671b04ae5e92edadbcd74137578c5c4c2576ef4234efbfa0cc",
    "prepara.py": "708c91cfd0490b05a5f27351557dd6f8f27cdc108fe2ab5003f356a4f77fe211",
}
RESULT = "60254847a95572cf3c90de923407f4a8ee2cdf4b273be9feddb1848441115c8d"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(raw):
    return sha256(raw).hexdigest()


def trusted_file_reader():
    raw = FILE_READER.read_bytes()
    require(sha(raw) == FILE_READER_SHA, "READER_PIN")
    namespace = {"__name__": "pinned_release_file_reader"}
    exec(compile(raw, str(FILE_READER), "exec"), namespace)
    return namespace["WindowsFiles"](), namespace["BasicInfo"], namespace["StandardInfo"]


def load_manifest(raw, expected=MANIFEST):
    require(sha(raw) == expected, "MANIFEST_PIN")
    receipt = json.loads(raw)
    require(receipt["schema"] == "BKL046_R18_RUNTIME_FIXTURE_PIN_V1" and
            Path(receipt["root"]) == ROOT, "MANIFEST_SCOPE")
    return receipt["files"]


def descendants(base, pinned):
    paths = [base / name for name in pinned]
    roots = {*base.parents, base}
    for path in paths:
        require(path.is_relative_to(base) and ".." not in path.relative_to(base).parts,
                "RELATIVE_PATH")
        roots.update(path.parents)
    return sorted(roots, key=lambda p: (len(p.parts), str(p).lower()))


def actual_python_members():
    return {"node.exe", *(p.relative_to(ROOT).as_posix()
                         for p in (ROOT / "python").rglob("*") if p.is_file())}


def file_guard(api, basic, standard, stack, path, expected, length=None):
    handle, stream = stack.enter_context(api.reader(path))

    def metadata():
        a = api.info(handle, 0, basic)
        b = api.info(handle, 1, standard)
        require(not a.attributes & 0x410 and b.links == 1 and not b.delete_pending
                and not b.directory, "FILE_TYPE")
        return api.identity(handle), a.creation, a.write, a.change, b.size

    before = metadata()
    require(length is None or before[-1] == length, "FILE_LENGTH")
    require(file_digest(stream, "sha256").hexdigest() == expected, "FILE_PIN")
    require(metadata() == before, "FILE_CHANGED")
    return before[0]


def check_exclusive_read(api, file, access):
    try:
        handle = api.open(file, access, 7, 0)
    except OSError as error:
        require(error.winerror == 32, f"Unexpected contention {error}")
    else:
        api.close_handle(handle)
        raise ValueError("Unexpected write or delete opening")


def exact_path(observed, relative):
    require(observed.is_absolute() and observed == ROOT / relative and observed.resolve(strict=True) == observed,
            "EXECUTABLE_PATH")


def sandbox_environment(incoming):
    return {name: incoming[name] for name in ("TEMP", "TMP", "COMPUTERNAME", "USERPROFILE", "APPDATA", "LOCALAPPDATA") if name in incoming} | {
        "SYSTEMROOT": WINSYS, "WINDIR": WINSYS,
        "PATH": WINSYS + r"\System32;" + WINSYS,
    }


def negative_controls(api, basic, standard, local, raw):
    def reject(expected, action):
        try:
            action()
        except ValueError as error:
            require(str(error) == expected, f"{expected}: {error}")
        else:
            raise AssertionError(expected)

    reject("MANIFEST_PIN", lambda: load_manifest(raw + b" "))
    reject("EXECUTABLE_PATH", lambda: exact_path(local / "python.exe", "python/python.exe"))
    with tempfile.TemporaryDirectory(prefix="replica-", dir=local) as folder:
        scratch = Path(folder).resolve()
        require(scratch.parent == local, "Scratch containment")
        path = scratch / "binary.dat"
        known = b"fixture-runtime-bytes"
        path.write_bytes(known)
        with ExitStack() as stack:
            reject("FILE_PIN", lambda: file_guard(api, basic, standard, stack, path, "0"*64))
        os.link(path, scratch / "alias.dat")
        with ExitStack() as stack:
            reject("FILE_TYPE", lambda: file_guard(api, basic, standard, stack, path, sha(known)))
        (scratch / "alias.dat").unlink()
        with ExitStack() as stack:
            file_guard(api, basic, standard, stack, path, sha(known), len(known))
            check_exclusive_read(api, path, 0x40000000)
            check_exclusive_read(api, path, 0x10000)
        with path.open("ab") as stream:
            stream.write(b"\n")
        require(path.read_bytes() == known+b"\n", "Fixture reopened")
    controlled = sandbox_environment({"NODE_OPTIONS": "--invalid-fixture-option",
                                      "NODE_PATH": "fixture",
                                      "PYTHONPATH": "fixture", "PYTHONHOME": "fixture"})
    require(set(controlled) == {"PATH", "SYSTEMROOT", "WINDIR"}, "Ambient loader settings")
    return ["alteredManifest", "wrongExecutablePath", "wrongFileDigest", "hardlinkedLeaf",
            "writeAndDeleteDeniedOnRetainedHandle", "ambientLoaderSettingsRemoved"]


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    local = Path(__file__).resolve().parent
    raw = (local / "runtime.json").read_bytes()
    manifest = load_manifest(raw)
    api, basic, standard = trusted_file_reader()
    controls = negative_controls(api, basic, standard, local, raw)
    node = ROOT / "node.exe"
    python = ROOT / "python/python.exe"
    exact_path(node, "node.exe")
    exact_path(python, "python/python.exe")
    exact_path(Path(sys.executable), "python/python.exe")
    runtime_dirs = descendants(ROOT, manifest)
    fixture_dirs = descendants(BASE, FIXTURE_FILES)

    with ExitStack() as stack:
        directories = {path: api.identity(stack.enter_context(api.directory(path)))
                       for path in dict.fromkeys([*runtime_dirs, *fixture_dirs])}
        require(actual_python_members() == set(manifest), "EXTRA_OR_MISSING_RUNTIME_FILES")
        for relative, row in manifest.items():
            file_guard(api, basic, standard, stack, ROOT / relative, row["sha256"], row["bytes"])
        for relative, digest in FIXTURE_FILES.items():
            file_guard(api, basic, standard, stack, BASE / relative, digest)

        incoming = dict(os.environ, NODE_OPTIONS="--invalid-fixture-option", PYTHONPATH="fixture")
        tested = subprocess.run([str(node), str(BASE / "collauda.cjs")],
                                env=sandbox_environment(incoming), cwd=BASE, capture_output=True,
                                check=False, timeout=30)
        require(tested.returncode == 0, tested.stderr.decode("utf-8", "replace"))
        observed = json.loads(tested.stdout)
        report_bytes = (BASE / "riscontro.json").read_bytes()
        require(sha(report_bytes) == RESULT, "BASELINE_REPORT_PIN")
        archived = json.loads(report_bytes)
        require(observed == archived, "Fixture result changed")
        require(actual_python_members() == set(manifest), "RUNTIME_MEMBERSHIP_DRIFT")
        require(all(api.identity(stack.enter_context(api.directory(path))) == file_id
                    for path, file_id in directories.items()), "DIRECTORY_IDENTITY_DRIFT")
    print(json.dumps(dict(schema="BKL046_R18_PINNED_RUNTIME_REPLICA_V1", runtimeFiles=len(manifest),
                          runtimeManifestSha256=MANIFEST, packageFiles=len(FIXTURE_FILES),
                          signedFixtureCases=len(archived["cases"]), sourceReportSha256=RESULT,
                          controls=controls, installedExecutablesChanged=False,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False,
                          pixInsightStarted=False, productionQualified=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
