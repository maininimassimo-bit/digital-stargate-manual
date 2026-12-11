from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import runpy
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).parent
PACKAGE = ROOT.parent / "BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210"
builder = runpy.run_path(str(PACKAGE / "pacchetto.py"))
control = runpy.run_path(str(PACKAGE / "controllo.py"))
_, manifest_raw, archive_raw, _, _, count = builder["runtime"]()
assert manifest_raw == (PACKAGE / "manifest-runtime.json").read_bytes()
assert archive_raw == (PACKAGE / "runtime.zip").read_bytes()
with TemporaryDirectory(prefix="decam-scm-r5-") as work:
    runtime = Path(work).resolve()
    manifest = json.loads(manifest_raw)
    with ZipFile(PACKAGE / "runtime.zip") as archive:
        assert archive.read("manifest.json") == manifest_raw
        (runtime / "manifest.json").write_bytes(manifest_raw)
        for row in manifest["files"]:
            relative = PurePosixPath(row["runtimePath"])
            assert not relative.is_absolute() and ".." not in relative.parts and len(relative.parts) == 2
            target = runtime.joinpath(*relative.parts)
            target.parent.mkdir(exist_ok=True)
            data = archive.read(row["runtimePath"])
            assert sha256(data).hexdigest() == row["sha256"]
            target.write_bytes(data)
    assert control["load_manifest"](runtime) == manifest
    parent = ROOT.parent / "BKL046-MARS-DECam-Bootstrap-Padre-V4-R2-20261210/manifest-candidato.json"
    result = subprocess.run([control["NODE"], ROOT/"collauda-mandato.cjs", parent, runtime],
                            capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))
    report = json.loads(result.stdout)
    assert report["historicalObserverReviewRefused"] is True
    assert report["sameObserverManifestAsLauncher"] is True
    relay = runpy.run_path(str(runtime/builder["RELAY"]))
    assert relay["verification_budget"](5025, 0, 32) == 5
    manifest_before = manifest["observerManifestSha256"]
    assert manifest_before == builder["OBSERVER_MANIFEST"]
    observer = runtime / builder["RELAY"]
    original = observer.read_bytes()
    observer.write_bytes(bytes([original[0] ^ 1]) + original[1:])
    try:
        control["load_manifest"](runtime)
    except ValueError as error:
        assert str(error) == "DECAM_SCM_RUNTIME_FILE_PIN"
    else:
        raise AssertionError("Tampered relay was accepted")
    report.update(runtimeMembers=count,deterministicRuntime=True,alteredRelayRefused=True,
                  boundedRelayClockTolerance=True)
    print(json.dumps(report,indent=2,sort_keys=True))
