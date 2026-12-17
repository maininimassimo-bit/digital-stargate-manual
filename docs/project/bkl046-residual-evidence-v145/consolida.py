"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-coefficiente-epoca-v1.zip"
base_name = "BKL046-WFC3-LMC-diagnosi-proiezione-v1.zip"
previous_archive = "8c5fae2bc7a1c5a6c3856f8aab17f642c99c7c4127bdaebd204f8a83a02176e4"
previous_knowledge = "4b962d578bad46797c13548eae054846a9c0d8db64f3859458fc33aca55840d4"
previous_ledger = "8a5d40362326b7ddc3d4e5c02f57cf57150f70084912fa4af8da1990fec530fb"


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
        assert digest(archive.read("conoscenza-v144.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v144.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v144.json").read_bytes()
ledger_raw = (previous / "rendiconto-v144.json").read_bytes()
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
prior_raw=(previous/"riepilogo.json").read_bytes()
assert digest(prior_raw)==protocol["diagnosticReference"]
prior=json.loads(prior_raw)
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert report["projected"]==prior["projected"]

def p90(values):
    rows=sorted(values)
    j=(len(rows)-1)*.9
    i=int(j)
    return rows[i]+(j-i)*(rows[i+1]-rows[i])

cells=[]
for cell,old in zip(report["comparisons"],prior["comparisons"],strict=True):
    compared=dict(cell)
    d=compared.get("relativeDiagnostic")
    extra=None
    if d:
        d=dict(d)
        extra=d.pop("freeTransport",None)
        compared["relativeDiagnostic"]=d
    assert compared==old
    if not extra:
        continue
    cells.append(extra)
    assert [r["sourceId"] for r in extra["rows"]]==[r["sourceId"] for r in d["rows"]]
    vals=[r["errorPx"] for r in extra["rows"]]
    assert abs(p90(vals)-extra["test"]["p90"])<1e-12
    assert sum(v>.25 for v in vals)==extra["test"]["aboveQuarter"]
    assert .06<extra["beta"]<.15 and extra["test"]["p90"]<d["scores"]["static_affine"]["test"]["p90"]
assert len(cells)==11 and sum(len(c["rows"]) for c in cells)==444
assert sum(c["test"]["aboveQuarter"] for c in cells)==8

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v145.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V145",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  comparableCells=11, matchedOccurrences=444, freeCoefficientDiagnostic=True, operationalAdmissionsChanged=False, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV145"] = report_sha
        row["nextScientificStepV145"] = ("Seek the exact upstream reference-list provenance and transfer the coefficient challenge "
                                         "to independent data before making any operational change.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V145_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v145.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v145.json",
         "rendiconto-v145.json","query.adql","gaia-covarianza.csv")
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
