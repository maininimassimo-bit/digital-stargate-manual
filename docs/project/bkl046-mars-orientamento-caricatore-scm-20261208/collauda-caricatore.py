"""Run import-only loader verification with positive and altered manifests."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).parent
source = Path(sys.argv[1])
loader = here/"carica_scm.py"
manifest = "manifest-scm.json"
raw = (source/manifest).read_bytes()
pin = sha256(raw).hexdigest()


def run(root, digest):
    return subprocess.run([sys.executable, "-I", "-S", "-B", str(loader), "--verify",
                           str(root), digest, "import-only"], capture_output=True, timeout=15)


def rejected(proc, reason):
    assert proc.returncode != 0 and reason.encode("ascii") in proc.stderr, proc.stderr.decode()
    return reason


positive = run(source, pin)
assert positive.returncode == 0 and not positive.stderr, positive.stderr.decode()
outcome = json.loads(positive.stdout)
assert outcome["verifiedFiles"] == 20 and outcome["dispatcherImported"] and not outcome["serviceStarted"]
results = {"cleanImport": outcome, "wrongManifest": rejected(run(source, "0"*64), "ZTF_LOADER_MANIFEST_PIN")}
with tempfile.TemporaryDirectory(prefix="orientation-loader-qualification-", dir="O:/") as folder:
    scratch = Path(folder)/"package"
    shutil.copytree(source, scratch)
    target = scratch/"probe/consumo-sonda.cjs"
    original = target.read_bytes()
    target.write_bytes(original+b"\n")
    results["alteredNodeDependency"] = rejected(run(scratch,pin), "ZTF_LOADER_MEMBER_PIN")
    target.write_bytes(original)
    body = json.loads(raw)
    body["files"] = [row for row in body["files"] if row["file"] != "probe/consumo-sonda.cjs"]
    without = json.dumps(body, sort_keys=True, separators=(",",":")).encode("ascii")
    (scratch/manifest).write_bytes(without)
    results["unlistedNodeDependencyPresentOnDisk"] = rejected(
        run(scratch,sha256(without).hexdigest()), "ZTF_LOADER_ENTRY")
    (scratch/manifest).write_bytes(raw)
    target = scratch/"probe/ingresso_servizio.py"
    target.write_bytes(target.read_bytes()+b"\n")
    results["alteredPythonDependency"] = rejected(run(scratch,pin), "ZTF_LOADER_MEMBER_PIN")

print(json.dumps(dict(results=results, package=pin, installedServiceChanged=False, serviceStarted=False,
                      productionAdmission=False, pixInsightStarted=False),indent=2))
