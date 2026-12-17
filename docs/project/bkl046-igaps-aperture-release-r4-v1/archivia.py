from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
lab, mirror = map(Path, sys.argv[1:])
names = ("README.md", "RICHIESTA-REVISIONE.md", "collaudo_replica.cjs", "guardian_replica.py",
         "parent_replica.py", "archivia.py", "riepilogo.json", "launcher-subject.json")
files = {name: (root / name).read_bytes() for name in names}
subject = json.loads(files["launcher-subject.json"])
subject_pin = sha256(files["launcher-subject.json"]).hexdigest()
assert subject_pin == "65f183c61bcaf1f8814522d8af6f88356632c17c6f462a2a5edffeff9c86fe55"
for name, pin in subject["memberSha256"].items():
    raw = (root / name).read_bytes()
    assert sha256(raw).hexdigest() == pin
    files["launcher/" + name] = raw
report = json.loads(files["riepilogo.json"])
assert [row["releases"] for row in report["scenarios"]] == [1, 0, 0, 0]
assert report["installedR4Replica"] and report["windowsProcessIdentity"] and report["guiEmulated"]
assert not report["canonicalAdmissionRequested"] and not report["pixInsightStarted"]
for row in report["scenarios"]:
    mode = row["mode"]
    state = lab / mode / "state-replica"
    acquired, = state.glob("*-acquired.json")
    original, = state.glob("*-original.json")
    expected = json.loads(acquired.read_bytes())
    assert expected["operation"] == subject["operation"] and expected["milestone"] == "BKL-046"
    reservation = expected["reservation"]
    receipt = state / (reservation + "-released.json")
    active = state / "active.json"
    files[f"{mode}/acquired.json"] = acquired.read_bytes()
    files[f"{mode}/original.json"] = original.read_bytes()
    if row["retained"]:
        assert not receipt.exists() and active.read_bytes() == acquired.read_bytes()
        files[f"{mode}/active.json"] = active.read_bytes()
    else:
        payload = json.loads(receipt.read_bytes())
        assert not active.exists() and payload["reservation"] == reservation and payload["parentExitCode"] == 0
        files[f"{mode}/released.json"] = receipt.read_bytes()
    for path in sorted((lab / mode / "dispatch").glob("*/*")):
        if path.is_file():
            files[f"{mode}/dispatch/{path.name}"] = path.read_bytes()
proof = {name: sha256(raw).hexdigest() for name, raw in files.items()}
files["impronte.json"] = (json.dumps(proof, indent=2) + "\n").encode()
local = root / mirror.name
with ZipFile(local, "x", ZIP_DEFLATED) as zipfile:
    for name, raw in files.items():
        zipfile.writestr(name, raw)
content = local.read_bytes()
with mirror.open("xb") as supplied:
    supplied.write(content)
assert mirror.read_bytes() == content
for target in (local, mirror):
    with ZipFile(target) as zipfile:
        assert zipfile.namelist() == list(files)
        assert all(zipfile.read(name) == raw for name, raw in files.items())
custody = dict(archiveSha256=sha256(content).hexdigest(), files=len(files), HReadback=True,
               KHostedVolumeReadback=True, subjectSha256=subject_pin)
(root / "custodia.json").write_bytes((json.dumps(custody, indent=2) + "\n").encode())
print(json.dumps(custody))
