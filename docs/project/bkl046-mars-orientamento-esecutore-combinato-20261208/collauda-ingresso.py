"""Load the integrated driver and exercise its pinned R4 fixture guard without SCM."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from uuid import uuid4

here = Path(__file__).parent
stage = Path(sys.argv[1])
sys.path[:0] = [str(here), str(stage)]
from consegna_fixture import replica_root

for name, path in (("controller_fixture", stage / "controller-fixture.py"),
                   ("osservatore_fixture_scm", stage / "osservatore-fixture-scm.py")):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
driver = run_path(str(here / "collauda-combinata.py"))
nonce = uuid4().hex[:24]
root = replica_root(nonce)
assert driver["local_scope"](nonce, root) == root
try:
    driver["local_scope"](nonce, Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1"))
except ValueError as error:
    assert str(error) == "ZTF_QT_RUN_SCOPE"
else:
    raise AssertionError("Canonical root accepted")

source = stage / "coordinator-fixture.py"
guard = stage / "guardiano-qt-replica-test.py"
with guard.open("xb") as file:
    file.write((here / "guardiano-qt-replica.py").read_bytes())
try:
    (root / "state").mkdir(parents=True)
    guard_call = [sys.executable,"-I","-S","-B",str(guard),str(root/"state"),"ordinary",str(source)]
    process = subprocess.Popen(guard_call, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        ready = driver["read_reply"](process.stdout, 12)
        assert ready["status"] == "LEASE_READY"
        reservation = ready["reservation"]
        record = root / "state" / "active.json"
        assert json.loads(record.read_text())["reservation"] == reservation
    finally:
        process.stdin.close()
        process.wait(timeout=15)
    assert (root / "state" / "active.json").is_file()
    wrong = subprocess.run([*guard_call[:5], "K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state",
                            "ordinary", str(source)], capture_output=True, timeout=15)
    assert wrong.returncode and b"ZTF_QT_GUARDIAN_ISOLATED_STATE" in wrong.stderr
finally:
    guard.unlink()
print(json.dumps(dict(driverImports=True, exactFixtureGuardianReachedLease=True,
    canonicalPathRejected=True, lostParentLeasePreserved=True, replica=str(root),
    scmStarted=False, guiStarted=False, nativeAdmission=False)))
