from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
mirror = Path(sys.argv[1])
names = ("README.md", "terminal_contract.py", "oracle_compare.py", "aperture_postexit.py",
         "exit_receipt.cjs", "postexit_cli.py", "postexit_handoff.cjs", "publish_archive.cjs",
         "archive_readback.py", "prepara_collaudo.py", "collaudo.cjs", "prova_deposito.cjs",
         "verifica_deposito.py", "riepilogo.json", "ricollaudo.json", "deposito.json", "archivia.py")
members = {name: (root / name).read_bytes() for name in names}
report, repeat, deposit = (json.loads(members[name]) for name in
                            ("riepilogo.json", "ricollaudo.json", "deposito.json"))
for run in (report, repeat):
    assert run["verifiedCases"] == 562 and run["comparedApertures"] == 1124
    assert run["archiveSha256"] == deposit["archiveSha256"]
    assert run["emulatedSupervisor"] and not run["canonicalAdmissionRequested"]
    assert not run["scientificClosure"] and not run["pixInsightStarted"]
assert deposit["copiesVerified"] == 2 and deposit["independentReadback"]
assert deposit["deliberatelyWrongReceiptRejected"] and not deposit["releaseAuthorized"]
scope = dict(status="OFFLINE_SIGNED_REPLAY_AND_DUAL_DEPOSIT_VERIFIED",
             members={name: sha256(raw).hexdigest() for name, raw in members.items()})
members["perimetro.json"] = (json.dumps(scope, indent=2) + "\n").encode()
(root / "perimetro.json").write_bytes(members["perimetro.json"])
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
               KHostedVolumeReadback=True)
(root / "custodia.json").write_bytes((json.dumps(receipt, indent=2) + "\n").encode())
print(json.dumps(receipt))
