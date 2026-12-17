"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror, diagnostic_base = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-diagnosi-proiezione-v1.zip"
base_name = "BKL046-WFC3-LMC-2026-visita-interna-v1.zip"
previous_archive = "aac3ccea0073d894896bf61588768afd870eabf17df2562af66b0ef3d773e7cb"
previous_knowledge = "1fcddb5442e98b0f18bb8c70603ffb7fb964646b49ba5aded09c617180fc36cc"
previous_ledger = "427da3c00319d896a352097e42e3f9ed0aedceb033c9f8e5b7c1d51d84b88b96"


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
        assert digest(archive.read("conoscenza-v143.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v143.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v143.json").read_bytes()
ledger_raw = (previous / "rendiconto-v143.json").read_bytes()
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
source_raw=(diagnostic_base/"riepilogo.json").read_bytes()
assert digest(source_raw)==protocol["previousReport"]
prior=json.loads(source_raw)
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert report["projected"]==prior["projected"]

def p90(values):
    rows=sorted(values)
    j=(len(rows)-1)*.9
    i=int(j)
    return rows[i]+(j-i)*(rows[i+1]-rows[i])

measured=[]
for cell,baseline in zip(report["comparisons"],prior["comparisons"],strict=True):
    assert {k:v for k,v in cell.items() if k!="relativeDiagnostic"}==baseline
    d=cell.get("relativeDiagnostic")
    if not d or d["state"]!="EVALUATED":
        continue
    measured.append(cell)
    base_ids={r["sourceId"] for r in cell["rows"] if "distances" in r}
    assert len(d["rows"])==cell["paired"] and {r["sourceId"] for r in d["rows"]}==base_ids
    assert d["training"]>=20 and all(sha256(s.encode()).digest()[0]%2==1 for s in base_ids)
    for tag,metric in d["scores"].items():
        values=[r["scores"][tag] for r in d["rows"]]
        assert abs(p90(values)-metric["test"]["p90"])<1e-12
        assert sum(v>.25 for v in values)==metric["test"]["aboveQuarter"]
    for model in ("translation","affine"):
        assert d["scores"]["static_"+model]["test"]["p90"]<d["scores"]["epoch_"+model]["test"]["p90"]
    assert d["scores"]["static_affine"]["test"]["p90"]<.25
assert len(measured)==11 and sum(c["paired"] for c in measured)==444

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v144.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V144",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  comparableCells=11, matchedOccurrences=444, operationalAdmissionsChanged=False, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV144"] = report_sha
        row["nextScientificStepV144"] = ("Verify the actual epoch convention of the archived Gaia-aligned WCS "
                                         "against independently registered positions before changing the propagation rule.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V144_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v144.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v144.json",
         "rendiconto-v144.json","query.adql","gaia-covarianza.csv")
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
