from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile
from zipfile import ZipFile

here = Path(__file__).parent
repo = Path(sys.argv[1])
bridge = runpy.run_path(str(here / "evidenza.py"))
attempt = repo / "BKL046-MARS-bootstrap-v494"
evidence = repo / "BKL046-MARS-riscontro-reale-v493"
attempt_bytes = (attempt / "tentativo.json").read_bytes()
reader = lambda leaf: (evidence / leaf).read_bytes()
def confirm(boot, read, raw=attempt_bytes, active=bridge["ACTIVE"]):
    return bridge["probe_receipt_pin"](raw, read, boot_id=boot, active_pin=active)

assert confirm(24, reader) == bridge["TERMINAL"]
for call, reason in (
    (lambda: confirm(25, reader), "TRANSITION_BOOTSTRAP_SCOPE"),
    (lambda: confirm(24.0, reader), "TRANSITION_BOOTSTRAP_SCOPE"),
    (lambda: confirm(24, reader, active="0"*64), "TRANSITION_BOOTSTRAP_SCOPE"),
    (lambda: confirm(24, reader, attempt_bytes + b"x"), "TRANSITION_BOOTSTRAP_SCOPE"),
    (lambda: confirm(24, lambda name: reader(name) + (b"x" if name == "probe-result.json" else b"")),
     "RECOVERY_READ_BINDER"),
    (lambda: confirm(24, lambda name: reader(name) + (b"x" if name == "probe-terminal.json" else b"")),
     "RECOVERY_READ_PINS"),
):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(reason)

def h(raw):
    return sha256(raw).hexdigest()

with ZipFile(repo / "BKL046-MARS-PJSR-SCM-output-v431.zip") as source:
    verifier = source.read("albero_installato.py")
assert h(verifier) == "4f2450095e76a2e6154734eeB4d84e2df8ba3c8cd9402afb83d1c1ff0a8c7ec3".lower()
acl = {}
exec(compile(verifier, "pinned-albero-installato.py", "exec"), acl)
base = repo / "BKL046-MARS-PJSR-SCM-pacchetto-v427.zip"
assert h(base.read_bytes()) == "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"
manifest = (attempt / "manifest-candidato.json").read_bytes()
manifest_pin = "a3659e695a40304d42abf1246fcb987a72ef0ed472e4040e2d905a5b4381c136"
config_pin = "1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd"
files, directories = acl["manifest_rows"](manifest, manifest_pin, config_pin)
replacements = {"worker-config.json": "worker-config.json", "service/service-config.json": "service-config.json"}
with tempfile.TemporaryDirectory(prefix="mars-transition-v495-") as scratch, ZipFile(base) as payload:
    root = Path(scratch).resolve(strict=True)
    for name in sorted(directories - {""}, key=lambda item: len(Path(item).parts)):
        (root / name).mkdir()
    for name in files:
        raw = ((attempt / replacements[name]).read_bytes() if name in replacements
               else payload.read("payload/" + name))
        with (root / name).open("xb") as target:
            target.write(raw)
    verified = acl["verify_tree"](root, manifest, manifest_pin, config_pin)
    assert verified["filesVerified"] == 804
    path = root / "worker-config.json"
    original = path.read_bytes()
    path.write_bytes(b" " + original[1:])
    try:
        acl["verify_tree"](root, manifest, manifest_pin, config_pin)
    except ValueError as exc:
        assert str(exc) == "PAYLOAD_HASH worker-config.json"
    else:
        raise AssertionError("altered worker accepted")
print(json.dumps({"replayedRealCommissioningEvidence": True, "negativeEvidenceCases": 6,
                  "stagedFixtureFilesVerified": verified["filesVerified"],
                  "changedWorkerRejected": True, "productionSecurityDescriptorsVerified": False,
                  "scmChanged": False, "nativeAdmission": False, "pixInsightStarted": False}, sort_keys=True))