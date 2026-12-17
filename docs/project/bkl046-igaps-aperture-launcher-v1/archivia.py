from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
mirror = Path(sys.argv[1])
subject_bytes = (root / "launcher-subject.json").read_bytes()
subject = json.loads(subject_bytes)
verification = json.loads((root / "soggetto-verificato.json").read_bytes())
assert sha256(subject_bytes).hexdigest() == verification["subjectSha256"]
assert verification["verifiedMembers"] == len(subject["memberSha256"]) == 51
report = json.loads((root / "riepilogo.json").read_bytes())
assert [s["releases"] for s in report["scenarios"]] == [1, 0, 0]
assert report["releaseSimulation"] and report["signedChannel"] and report["independentDualReadback"]
assert not report["canonicalAdmissionRequested"] and not report["pixInsightStarted"]
members = {name: (root / name).read_bytes() for name in subject["memberSha256"]}
assert all(sha256(raw).hexdigest() == subject["memberSha256"][name] for name, raw in members.items())
names = ("launcher-subject.json", "soggetto-verificato.json", "riepilogo.json", "README.md",
         "congela.cjs", "collaudo_canale.cjs", "fixture_parent.py", "archivia.py")
members.update({name: (root / name).read_bytes() for name in names})
local = root / mirror.name
with ZipFile(local, "x", ZIP_DEFLATED) as archive:
    for name, raw in members.items():
        archive.writestr(name, raw)
content = local.read_bytes()
with mirror.open("xb") as target:
    target.write(content)
assert mirror.read_bytes() == content
for target in (local, mirror):
    with ZipFile(target) as archive:
        assert archive.namelist() == list(members)
        assert all(archive.read(name) == raw for name, raw in members.items())
receipt = dict(archiveSha256=sha256(content).hexdigest(), files=len(members), HReadback=True,
               KHostedVolumeReadback=True, subjectSha256=verification["subjectSha256"])
(root / "custodia.json").write_bytes((json.dumps(receipt, indent=2) + "\n").encode())
print(json.dumps(receipt))
