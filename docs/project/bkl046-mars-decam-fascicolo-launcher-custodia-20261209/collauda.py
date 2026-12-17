"""Verify the frozen bundle from a clean directory, with no native entry invocation."""

import importlib
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


sys.path.insert(0, str(Path(__file__).resolve().parent))
from pacchetto import ARCHIVE, EXTERNAL, MANIFEST, NUMERICAL, sources, verify


def refuse(action, reason):
    try:
        action()
    except ValueError as exc:
        assert str(exc) == reason, exc
    else:
        raise AssertionError(reason)


def check_imports(package):
    with ZipFile(ARCHIVE) as archive:
        for name in archive.namelist():
            path = package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(name))
    paths = sorted({str((package / name).parent) for name, _ in sources() if "/finali/" not in name
                    and not name.startswith("vendor/")})
    sys.path[:0] = [*paths, str(package / "vendor"), str(NUMERICAL)]
    modules = {}
    for name, _ in sources():
        file = package / name
        if file.suffix == ".cjs":
            node = next(path for path in EXTERNAL if path.name == "node.exe")
            subprocess.run([node, "--check", file], capture_output=True, check=True, timeout=10)
        if not name.startswith("vendor/") and file.suffix == ".py":
            module = "custodia_materiali" if name.endswith("Custodia-Profilo-Differenziale-20261209/custodia.py") else file.stem
            if module == "custodia_materiali":
                spec = importlib.util.spec_from_file_location(module, file)
                instance = importlib.util.module_from_spec(spec)
                sys.modules[module] = instance
                spec.loader.exec_module(instance)
            modules[module] = file
    for module, file in modules.items():
        found = importlib.import_module(module)
        assert Path(found.__file__).resolve() == file.resolve(), (module, found.__file__, file)
    from tentativo import AdmittedNativeAttempt
    from tools.scientific_transients.local_registry import safe_path
    from tools.scientific_transients.native_read_locks import _WindowsFiles

    parent = AdmittedNativeAttempt(source=BytesIO(), sink=BytesIO(), package=package, paths={},
                                  safe_path=safe_path, file_api=_WindowsFiles())
    arguments = dict(scope={"operation": "other"}, ack={}, grant={}, guardian_pid=0, nonce="",
                     reviewed_ui={}, invocations={})
    refuse(lambda: parent.run(**arguments), "DECAM_NATIVE_PARENT_ORIGINAL")
    refuse(lambda: parent.run(**arguments), "DECAM_NATIVE_PARENT_NO_RETRY")
    return len(modules)


def main(pin):
    report = verify(MANIFEST, ARCHIVE, pin, installed=True)
    with TemporaryDirectory(prefix="decam-review-v3-") as directory:
        fixture = Path(directory)
        altered_manifest = fixture / "manifest.json"
        altered_manifest.write_bytes(MANIFEST.read_bytes() + b"\n")
        refuse(lambda: verify(altered_manifest, ARCHIVE, pin), "DECAM_REVIEW_MANIFEST_PIN")
        altered_archive = fixture / "launcher.zip"
        altered_archive.write_bytes(ARCHIVE.read_bytes() + b"\x00")
        refuse(lambda: verify(MANIFEST, altered_archive, pin), "DECAM_REVIEW_ARCHIVE_PIN")
        report["packagedPythonImports"] = check_imports(fixture / "unpacked")
    report.update(manifestSha256=sha256(MANIFEST.read_bytes()).hexdigest(),
                  changedManifestRefused=True, changedArchiveRefused=True, wrongOperationRefused=True,
                  repeatedAttemptRefused=True, pixInsightStarted=False)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
