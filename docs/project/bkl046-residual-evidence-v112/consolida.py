"""Conserve the diagnostic and advance the knowledge chain by one addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
old, old_h, mirror = map(Path,sys.argv[1:])
OLD_ZIP="8a8396a37b3892479ab9f40fc8d85ca528b7906d70811fc59e013b75be7bc088"
REPORT="98cd4d20618c0e43f46a920ecee12b13b2a1117e8a304319d493597674090bbe"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


know=(old/"conoscenza-v111.json").read_bytes()
state=(old/"rendiconto-v111.json").read_bytes()
for file in (old/old_h.name,old_h):
    assert pin(file.read_bytes())==OLD_ZIP
    with ZipFile(file) as archive:
        assert archive.read("conoscenza-v111.json")==know and archive.read("rendiconto-v111.json")==state
prior=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==pin(know)
assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
replayed={}
for name in ("geometria.json","ordine-indice.json","riepilogo.json"):
    raw=(root/name).read_bytes()
    assert raw==(root/"replay"/name).read_bytes()
    replayed[name]=pin(raw)
assert replayed["riepilogo.json"]==REPORT
summary=json.loads((root/"riepilogo.json").read_bytes())
index=json.loads((root/"ordine-indice.json").read_bytes())
assert summary["detailsSha256"]==replayed["geometria.json"]
assert summary["roleTotals"]==dict(ref2Only=0,partner2Only=198,both2=260,neither2=848)
assert summary["allReferencePosesEarlier"] and not summary["referencePoseOrderIdentifiable"]
assert index["counts"]=={"nominalFirst":1120} and index["nights"]=={"nominalFirst":42}
assert not index["offsetFirstMetadataCandidates"] and not index["samePointingDiagnosticControls"]
assert not summary["scientificClosure"] and not summary["pixInsightStarted"]
record=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V112",parentSha256=pin(know),
            baseVersion=prior["baseVersion"],baseDeliverySha256=prior["baseDeliverySha256"],
            axis="NOISE_FLUX/3",reportSha256=REPORT,metadataOrderSha256=replayed["ordine-indice.json"],
            roleTotals=summary["roleTotals"],referencePoseOrderIdentifiable=False,
            scope="Exploratory WCS diagnostic of an existing cohort; no new photometric measurements.",
            scientificClosures=0,finalKnowledgeAccepted=False)
result=save("conoscenza-v112.json",record)
axes=[dict(row,additionalEvidenceV112=REPORT,
          nextScientificStepV112="Find actual chronology variation or reciprocal detector transitions in a differently designed cohort. Keep v111 directional replication and exact native replay distinct.")
      if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV112" in row for row in axes)==1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V112_ADDENDUM",axes=axes,
              previousLedgerSha256=pin(state),knowledgeSha256=result)
save("rendiconto-v112.json",ledger)
names=("README.md","geometria.py","geometria.json","riepilogo.json","ordine-indice.py",
       "ordine-indice.json","ordine-indice-primo.json","consolida.py","conoscenza-v112.json",
       "rendiconto-v112.json")
files={name:(root/name).read_bytes() for name in names}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as zipfile:
    for name,raw in files.items():
        zipfile.writestr(name,raw)
content=local.read_bytes()
with mirror.open("xb") as stream:
    stream.write(content)
assert mirror.read_bytes()==content
for path in (local,mirror):
    with ZipFile(path) as zipfile:
        assert zipfile.namelist()==list(files)
        assert all(zipfile.read(name)==raw for name,raw in files.items())
receipt=dict(archiveSha256=pin(content),files=len(files),replayByteIdentical=replayed,
             HReadback=True,KHostedVolumeReadback=True,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
