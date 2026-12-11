"""Verify retained NTFS handles and adversarial manifests in expendable storage."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
sys.path[:0] = [str(Path(__file__).parent), str(root / "probe")]
from custodia_launcher import hold_launcher

schema = "BKL046_ZTF_ORIENTATION_PLAN_BRIDGE_REPLICA_V1"
pin = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
members = ("probe/avvia_sonda.py", "probe/controlla_sonda.py", "probe/ponte-sonda.cjs")

def refused(action, message):
    try:
        action()
    except ValueError as exc:
        assert str(exc) == message, str(exc)
    else:
        raise AssertionError(message)
    return message

def external(action, path, other):
    code = "import os,sys; p=sys.argv[2]; " + (
        "open(p,'r+b').close()" if action == "write" else "os.rename(p,sys.argv[3])")
    return subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code,
                           action, str(path), str(other)],
                          capture_output=True, timeout=5)

with tempfile.TemporaryDirectory(prefix="orientation-custody-", dir="O:/") as folder:
    scratch = Path(folder)
    staged = scratch / "package"
    area = staged / "probe"
    area.mkdir(parents=True)
    file = area / "entry.py"
    payload = b"pass\n"
    file.write_bytes(payload)
    row = dict(file="probe/entry.py", sha256=sha256(payload).hexdigest(), bytes=len(payload))
    manifest = staged / "manifest.json"

    def stage(rows):
        raw = json.dumps(dict(schema=schema, files=rows), sort_keys=True).encode("ascii")
        manifest.write_bytes(raw)
        return sha256(raw).hexdigest()

    def check(digest, required=("probe/entry.py",)):
        with hold_launcher(staged, "manifest.json", digest, schema, required) as confirm:
            assert confirm()

    signed_pin = stage([row])
    renamed = scratch / "moved"
    with hold_launcher(staged, "manifest.json", signed_pin, schema, (row["file"],)) as confirm:
        for path in (manifest, file):
            output = external("write", path, renamed)
            assert output.returncode == 1 and b"PermissionError" in output.stderr
        for path in (file, area, staged):
            output = external("rename", path, renamed)
            assert output.returncode == 1, (path, output)
        assert confirm()

    assert external("write", file, renamed).returncode == 0
    assert external("rename", file, renamed).returncode == 0
    renamed.rename(file)
    results = dict(writesDeniedWhileHeld=True, renamesDeniedWhileHeld=True,
                   availableAfterRelease=True)
    signed_pin = stage([row])
    file.write_bytes(b"fail\n")
    results["alteredMember"] = refused(lambda: check(signed_pin), "ZTF_ORIENTATION_LAUNCH_PIN")
    file.write_bytes(payload)
    results["differentManifest"] = refused(lambda: check("0" * 64), "ZTF_LAUNCHER_CUSTODY_MANIFEST")
    results["missingEntry"] = refused(lambda: check(signed_pin, ("probe/absent.py",)), "ZTF_LAUNCHER_CUSTODY_MISSING")
    bad = stage([row, dict(row, file="probe/ENTRY.PY")])
    results["caseAlias"] = refused(lambda: check(bad), "ZTF_LAUNCHER_CUSTODY_DUPLICATE")
    bad = stage([dict(row, file="probe/../manifest.json")])
    results["parentTraversal"] = refused(lambda: check(bad), "ZTF_LAUNCHER_CUSTODY_PATH")

with hold_launcher(root, "manifest.json", pin, schema, members) as confirm:
    assert confirm()
    count = len(json.loads((root / "manifest.json").read_bytes())["files"])
assert count == 164
print(json.dumps(dict(results=results, bridgeFilesRetained=count, installedFilesModified=False,
                      canonicalRegistryRead=False, nativeAdmission=False, pixInsightStarted=False),
                 indent=2))
