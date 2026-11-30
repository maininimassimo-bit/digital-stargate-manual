"""Advance the BKL-046 evidence ledger and verify readback on H and K."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
previous, storage = map(Path, sys.argv[1:])
prior_knowledge = "7af387f1bc9c7209c2b6129b962d2f5effc5a06527e85131589e5d80f704c582"
prior_ledger = "023e0beda221d24001834c66c26c517d6f42080a3a041dc4ac67014fd9d81a17"
prior_archive = "7180801f310cab792510416dd5b9e7484a93308ba6a5edb82a2bd4aa8e480793"
target = "BKL046-GRW70-PSF-ali-v1.zip"


def pin(raw):
    return sha256(raw).hexdigest()


def load(path, expected):
    raw = path.read_bytes()
    assert pin(raw) == expected, path
    return json.loads(raw)


def save(name, content):
    data = (json.dumps(content, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with (root / name).open("xb") as output:
        output.write(data)
    assert (root / name).read_bytes() == data
    return pin(data)


for parent in (previous, storage):
    path = parent / "BKL046-GD153-ePSF-ali-v1.zip"
    assert pin(path.read_bytes()) == prior_archive
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v122.json")) == prior_knowledge
        assert pin(archive.read("rendiconto-v122.json")) == prior_ledger

base = load(previous / "conoscenza-v122.json", prior_knowledge)
ledger = load(previous / "rendiconto-v122.json", prior_ledger)
assert ledger["knowledgeSha256"] == prior_knowledge
assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
verified = json.loads((root / "verifica.json").read_bytes())
report = load(root / "riepilogo.json", verified["reportSha256"])
assert pin((root / "misura.py").read_bytes()) == verified["programSha256"]
assert verified["byteIdenticalReplay"] and verified["matchedPixelSupport"] and verified["axesClosed"] == 0
protocol = load(root / "protocollo.json", report["protocolSha256"])
keys = set(protocol["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "FILTER_COLOR/3"}
knowledge = save("conoscenza-v123.json", dict(
    schema="BKL046_KNOWLEDGE_ADDENDUM_V123", parentSha256=prior_knowledge,
    baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
    axes=sorted(keys), reportSha256=verified["reportSha256"], diagnostics=verified["byChipBand"],
    observedTargets=2, testedInThisAddendum=1, scientificClosures=0, finalKnowledgeAccepted=False))
ledger["axes"] = [dict(row, additionalEvidenceV123=verified["reportSha256"], nextScientificStepV123=(
    "Test detector and focus transfer across independent objects at matched band and epoch. "
    "For centroid validation use a separately qualified astrometric reference and for wing validation "
    "preserve the independent pixel masks.")) if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV123" in row for row in ledger["axes"]) == 3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V123_ADDENDUM", previousLedgerSha256=prior_ledger,
              knowledgeSha256=knowledge)
save("rendiconto-v123.json", ledger)

names = ("README.md", "protocollo.json", "misura.py", "verifica.py", "predizioni.json", "riepilogo.json",
         "verifica.json", "conoscenza-v123.json", "rendiconto-v123.json", "consolida.py")
files = {name: (root / name).read_bytes() for name in names}
local = root / target
mirror = storage / target
with ZipFile(local, "x", ZIP_DEFLATED) as archive:
    for name, raw in files.items():
        archive.writestr(name, raw)
original = local.read_bytes()
with mirror.open("xb") as output:
    output.write(original)
assert mirror.read_bytes() == original
for path in (local, mirror):
    with ZipFile(path) as archive:
        assert archive.namelist() == list(files)
        assert all(archive.read(name) == raw for name, raw in files.items())
receipt = dict(archiveSha256=pin(original), files=len(files), HReadback=True,
               KHostedVolumeReadback=True, byteIdenticalReplay=True, scientificClosures=0)
save("custodia.json", receipt)
print(json.dumps(receipt))
