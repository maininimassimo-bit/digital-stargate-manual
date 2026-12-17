"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-visite-distinte-v1.zip"
base_name = "BKL046-WFC3-OmegaCen-pose-brevi-v1.zip"
previous_archive = "6503de3fdf1b97bbe1347c38ffe02b02d80720ff2e0110cc65f74c14eb4c3ae7"
previous_knowledge = "86b4c56c4bea2b323a28f753400498be845cdb4f90d3d2ae6df1bd6a56d454e1"
previous_ledger = "55b576b843609f0aef970d8ed4c0e406ece2d99eff43aa691f76da6bc53e567b"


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
        assert digest(archive.read("conoscenza-v136.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v136.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v136.json").read_bytes()
ledger_raw = (previous / "rendiconto-v136.json").read_bytes()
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
assert report["independentVisit"] and not report["independentField"] and not report["absoluteTruth"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["comparisons"])==16 and len(report["projected"])==10 and len(report["exposures"])==5
methods=("peak3","fixed5","fixed7")
routine=[]
bad=[]
for cell in report["comparisons"]:
    rows=cell["rows"]
    assert len(rows)==cell["holdoutOverlap"]==len({r["sourceId"] for r in rows})
    common=[r for r in rows if all(all(v=="MEASURED" for v in r[key].values())
                                    for key in ("anchorState","targetState"))]
    assert len(common)==cell["paired"]
    if cell["state"]=="INSUFFICIENT_COMMON_PAIRS":
        assert len(common)<20 and not cell["measures"]
        continue
    assert cell["state"]=="EVALUATED" and all(t>=8 for t in cell["training"])
    assert len(common)>=20
    for method in methods:
        for i,kind in enumerate(("raw","translation")):
            values=sorted(r["distances"][method][i] for r in common)
            observed=cell["measures"][method][kind]
            j=(len(values)-1)*.9
            index=int(j)
            assert abs(observed["median"]-median(values))<1e-12
            assert abs(observed["p90"]-(values[index]+(j-index)*(values[index+1]-values[index])))<1e-12
            assert observed["aboveQuarter"]==sum(v>.25 for v in values)
    if cell["exposure"]=="iabj01yzq":
        bad.append(cell)
    else:
        routine.append(cell)
assert len(routine)==4 and len(bad)==1
assert sum(c["paired"] for c in routine)==722 and bad[0]["paired"]==26
assert sum(c["measures"]["peak3"]["translation"]["aboveQuarter"] for c in routine)==134
assert sum(c["measures"]["fixed7"]["translation"]["aboveQuarter"] for c in routine)==10
assert all(bad[0]["measures"][method]["translation"]["aboveQuarter"]==26 for method in methods)

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v137.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V137",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=5, independentlyObservedVisits=2, comparedCells=16, evaluatedCells=5, admittedOccurrences=748, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV137"] = report_sha
        row["nextScientificStepV137"] = ("Qualify a training-only ambiguity and coverage check before setting a centroid policy "
                                         "and validate on an independent field while retaining cross-visit counterexamples.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V137_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v137.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v137.json", "rendiconto-v137.json", "query.adql", "gaia-covarianza.csv", "acquisisci.py")
files = {name: (root / name).read_bytes() for name in members}
path = root / output
with ZipFile(path, "x", ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name, data)
raw_archive = path.read_bytes()
with (mirror / output).open("xb") as file:
    file.write(raw_archive)
assert (mirror / output).read_bytes() == raw_archive
for path in (path, mirror / output):
    with ZipFile(path) as archive:
        assert archive.namelist() == list(files)
        assert all(archive.read(name) == data for name, data in files.items())
verified = dict(reportSha256=report_sha, archiveSha256=digest(raw_archive), files=len(files),
                HReadback=True, KHostedVolumeReadback=True, byteIdenticalReplay=True, scientificClosures=0)
write("custodia.json", verified)
print(json.dumps(verified))
