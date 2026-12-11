"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-maschere-pixel-caldi-v1.zip"
base_name = "BKL046-WFC3-LMC-visite-distinte-v1.zip"
previous_archive = "5c6242bd8095248851817c39e3daafcccdc5024270b6801308c9a98e6db75e74"
previous_knowledge = "824ba8bb1b05340c8e52eb6963e3afae19777bfcbf91e9579d3949f85417c6e7"
previous_ledger = "2dc361f6165018cdc5727c3dff5374e799cf3f094e41231c7abecfcee9dbb707"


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
        assert digest(archive.read("conoscenza-v140.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v140.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v140.json").read_bytes()
ledger_raw = (previous / "rendiconto-v140.json").read_bytes()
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
assert len(report["groups"])==10 and sum(g["cleanStars"] for g in report["groups"])==2025
assert report["observedDqMasksSyntheticPlacement"] and not report["actualLateCentroidsValidated"]
assert not report["absoluteTruth"] and report["scientificClosures"]==report["nativeExecutions"]==0
totals={method:[0,0,0,0] for method in ("direct","symmetric")}

def p90(values):
    values=sorted(values)
    j=.9*(len(values)-1)
    i=int(j)
    return values[i]+(j-i)*(values[i+1]-values[i])

for group in report["groups"]:
    rows=group["rows"]
    assert len(rows)==group["cleanStars"]==len({r["sourceId"] for r in rows})
    assert all(1<=r["hotPixels"]<=12 for r in rows)
    common=[r for r in rows if r["direct"]["status"]==r["symmetric"]["status"]=="MEASURED"]
    for method in totals:
        measured=[r[method]["errorPx"] for r in rows if r[method]["status"]=="MEASURED"]
        shared=[r[method]["errorPx"] for r in common]
        a,b=group["summary"][method],group["matchedSupport"][method]
        assert a["measured"]==len(measured) and b["n"]==len(shared)
        assert abs(a["p90"]-p90(measured))<1e-12 and abs(b["p90"]-p90(shared))<1e-12
        assert a["tail025"]==sum(v>.25 for v in measured) and b["tail01"]==sum(v>.1 for v in shared)
        for i,v in enumerate((len(measured),len(shared),a["tail025"],b["tail01"])):
            totals[method][i]+=v
    assert group["matchedSupport"]["symmetric"]["p90"]<group["matchedSupport"]["direct"]["p90"]
assert totals==dict(direct=[1325,1322,0,11],symmetric=[1322,1322,0,14])

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v141.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V141",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  cleanReferences=405, syntheticMaskAssignments=2025, comparableAssignments=1322, actualLateValidation=False, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV141"] = report_sha
        row["nextScientificStepV141"] = ("Challenge supported hot-only masks on actual late exposures "
                                         "and retain independent transfer and failure denominators.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V141_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v141.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v141.json",
         "rendiconto-v141.json","query.adql","gaia-covarianza.csv")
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
