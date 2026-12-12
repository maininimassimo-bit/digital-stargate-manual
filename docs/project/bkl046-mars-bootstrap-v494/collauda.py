from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

here = Path(__file__).parent
ns = runpy.run_path(str(here / "prepara.py"))
base, probe = (Path(arg) for arg in sys.argv[1:])
old_archive, evidence = base.read_bytes(), probe.read_bytes()
rebuilt = ns["prepare"](old_archive, evidence)
assert all((here / file).read_bytes() == raw for file, raw in rebuilt.items())
with ZipFile(base) as archive:
    old_worker = json.loads(archive.read("payload/worker-config.json"))
    old_service = json.loads(archive.read("payload/service/service-config.json"))
    old_manifest = json.loads(archive.read("manifest-candidato.json"))
worker, service, manifest, attempt = (json.loads(rebuilt[name]) for name in
    ("worker-config.json", "service-config.json", "manifest-candidato.json", "tentativo.json"))
def changes(old, new):
    assert set(old) == set(new)
    return {key for key, value in old.items() if new[key] != value}
assert changes(old_worker, worker) == {"attempt", "bootId"}
assert changes(old_service, service) == {"workerPolicySha256"}
assert changes(old_manifest, manifest) == {"attemptRecordSha256", "configurationSha256", "files"}
assert old_worker["bootId"] == 23 and worker["bootId"] == attempt["bootId"] == 24
assert worker["attempt"] == attempt["attempt"] and worker["attempt"] != old_worker["attempt"]
assert not attempt["nativeAdmission"] and not attempt["pixInsight"] and not attempt["startDuringDeployment"]
pairs = list(zip(old_manifest["files"], manifest["files"], strict=True))
assert all(before["path"] == after["path"] for before, after in pairs)
assert {before["path"] for before, after in pairs if before != after} == {
    "worker-config.json", "service/service-config.json"}
for source, report, reason in ((old_archive + b"x", evidence, "BOOTSTRAP_PACKAGE_PIN"),
                               (old_archive, evidence + b"x", "BOOTSTRAP_PROBE_PIN")):
    try:
        ns["prepare"](source, report)
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(reason)
print(json.dumps({"baseFilesVerified": len(pairs), "payloadFilesChanged": 2, "bootId": 24,
                  "exactRebuild": True, "tamperedInputsRejected": True, "attempt": worker["attempt"],
                  "scope": "OFFLINE_BOOTSTRAP_CONFIGURATION", "serviceStarted": False,
                  "pixInsightStarted": False, "nativeAdmission": False}, sort_keys=True))