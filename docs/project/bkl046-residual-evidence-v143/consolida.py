"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-2026-visita-interna-v1.zip"
base_name = "BKL046-WFC3-LMC-maschere-applicate-v1.zip"
previous_archive = "9e693b48e6a145ce97436e0b6ff6cff4fe283c07f35b84750055dc69c6e627fc"
previous_knowledge = "0980b6426a2b1533988e6b3497b539863dc37721a5f60d3e6c36c27af9c22f38"
previous_ledger = "1cdabf661810490b4c1a216ff45b68ebdc9e4a063d1a65d37a35889d3cd88ecb"


def digest(raw):
    return sha256(raw).hexdigest()


def write(name, data):
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    path = root / name
    if not path.exists():
        with path.open("xb") as file:
            file.write(raw)
    assert (root / name).read_bytes() == raw
    return digest(raw)


for path in (previous / base_name, mirror / base_name):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==previous_archive
    with ZipFile(path) as archive:
        assert digest(archive.read("conoscenza-v142.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v142.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v142.json").read_bytes()
ledger_raw = (previous / "rendiconto-v142.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
report=json.loads(raw)
protocol_raw=(root/"protocollo.json").read_bytes()
protocol=json.loads(protocol_raw)
assert digest(protocol_raw)==report["protocolSha256"]
assert digest((root/"query.adql").read_bytes())==protocol["querySha256"]
assert digest((root/"gaia-covarianza.csv").read_bytes())==protocol["catalog"]
assert digest((previous/"riepilogo.json").read_bytes())==protocol["previousReport"]
assert report["actualLateExposureMasks"] and not report["independentVisit"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["comparisons"])==40 and len(report["projected"])==10
checks=json.loads((root/"verifica.json").read_bytes())
assert checks["reportSha256"]==digest(raw) and checks["byteIdenticalReplay"]
assert checks["acceptedAndEvaluated"]==4 and checks["acceptedAnchorsOnly"]==6
assert checks["acceptedOccurrences"]==129 and checks["acceptedSymmetricAboveQuarter"]==6
triplets=checks["sameSourceTriplets"]
assert len(triplets)==5 and sum(x["count"] for x in triplets)==87
assert all(t["sameVisit"]["p90"]<.25<t["earlierToReference"]["p90"]
           and t["sameVisit"]["p90"]<t["earlierToExposure"]["p90"] for t in triplets)

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v143.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V143",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  lateExposures=5, comparedCells=40, acceptedAndEvaluated=4, acceptedOccurrences=129, tripletOccurrences=87, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV143"] = report_sha
        row["nextScientificStepV143"] = ("Diagnose residual cross-epoch registration and Gaia association errors "
                                         "using same-source triples, unaffected references and independent positions.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V143_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v143.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v143.json",
         "rendiconto-v143.json","verifica.py","verifica.json","query.adql","gaia-covarianza.csv")
files={name:(root/name).read_bytes() for name in members}
local=root/output
target=mirror/output
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,content in files.items():
        archive.writestr(name,content)
content=local.read_bytes()
with target.open("xb") as file:
    file.write(content)
assert target.read_bytes()==content
for path in (local,target):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(files)
        assert all(archive.read(name)==raw for name,raw in files.items())
receipt=dict(reportSha256=digest(raw),archiveSha256=digest(content),files=len(files),
             HReadback=True,KHostedVolumeReadback=True,byteIdenticalReplay=True,scientificClosures=0)
write("custodia.json",receipt)
print(json.dumps(receipt))
