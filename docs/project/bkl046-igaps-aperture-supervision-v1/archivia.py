from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
mirror, previous = map(Path, sys.argv[1:])
report = json.loads((root / "riepilogo.json").read_bytes())
results = report["results"]
assert len(results) == 9 and results[0]["state"] == "NATIVE_EXITED"
assert all(item["state"] == "HOLD" and item["error"] for item in results[1:])
assert report["hardwareWindowEmulated"] and not report["pixInsightStarted"]
assert not report["canonicalAdmissionRequested"]
names = ("terminal_contract.py", "terminal_console.py", "supervisor_ui.py", "native_parent.py",
         "collaudo.py", "archivia.py", "README.md", "riepilogo.json", "aperture-seal.fixture.json")
members = {name: (root / name).read_bytes() for name in names}
sources = ("native_identity.py", "owned_window.py", "window_identity.py", "owned_console.py",
           "capture_worker.py", "startup_intent.py")
scope = dict(scope="APERTURE_TERMINAL_SUPERVISOR_OFFLINE", pixInsightStarted=False,
             members={name: sha256(raw).hexdigest() for name, raw in members.items()},
             inheritedFromBilinearCandidate={name: sha256((previous / name).read_bytes()).hexdigest()
                                             for name in sources})
members["perimetro.json"] = (json.dumps(scope, indent=2) + "\n").encode()
(root / "perimetro.json").write_bytes(members["perimetro.json"])
local = root / mirror.name
with ZipFile(local, "x", ZIP_DEFLATED) as archive:
    for name, raw in members.items():
        archive.writestr(name, raw)
content = local.read_bytes()
with mirror.open("xb") as output:
    output.write(content)
assert mirror.read_bytes() == content
for target in (local, mirror):
    with ZipFile(target) as archive:
        assert archive.namelist() == list(members)
        assert all(archive.read(name) == raw for name, raw in members.items())
receipt = dict(archiveSha256=sha256(content).hexdigest(), files=len(members),
               HReadback=True, KHostedVolumeReadback=True)
(root / "custodia.json").write_bytes((json.dumps(receipt, indent=2) + "\n").encode())
print(json.dumps(receipt))
