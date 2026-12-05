"""Record the cross-epoch stellar uncertainty validation in the knowledge chain."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

OLD={
    "conoscenza-v108.json":"8ff476d727899dfabfc44c05d712780a113e27868abef52c8531aefb7094f3dd",
    "rendiconto-v108.json":"8e2df85ea75e159856052ff04e49d8dc5498055de684b73946e36b24b8898d04"
}
REPORT="c6e109e4664a6f69e840d115ed7ea03bf862d6772b8db7b0ed8eb1a6d4ca77c0"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, digest):
    raw=path.read_bytes()
    assert pin(raw)==digest
    return json.loads(raw)


def write(path, data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as out:
        out.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main(root, prior, copy):
    for archive in (prior/copy.name,copy):
        with ZipFile(archive) as backing:
            assert all(pin(backing.read(name))==digest for name,digest in OLD.items())
    before=read(prior/"conoscenza-v108.json",OLD["conoscenza-v108.json"])
    ledger=read(prior/"rendiconto-v108.json",OLD["rendiconto-v108.json"])
    assert ledger["knowledgeSha256"]==OLD["conoscenza-v108.json"]
    assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    assert all(row["open"] for row in ledger["axes"])
    assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
    report=read(root/"riepilogo.json",REPORT)
    assert not report["transferredTermRefitOn2003"] and not report["scientificClosure"]
    assert sum(row["scored"] for row in report["fields"])==562
    assert sum(row["withinTwoSigmaTransferred"] for row in report["fields"])==539
    result={"schema":"BKL046_KNOWLEDGE_ADDENDUM_V109","parentSha256":OLD["conoscenza-v108.json"],
            "baseVersion":before["baseVersion"],"baseDeliverySha256":before["baseDeliverySha256"],
            "axis":"NOISE_FLUX/3","reportSha256":REPORT,"fields":report["fields"],
            "trainEpoch":2013,"evaluationEpoch":2003,"noTargetEpochRefit":True,
            "scope":"Transfer of the empirical uncertainty term, conditional on within-pair scaling held out by CCD.",
            "finalKnowledgeAccepted":False,"scientificClosures":0}
    saved=write(root/"conoscenza-v109.json",result)
    axes=[dict(row,additionalEvidenceV109=REPORT,
               nextScientificStepV109="Define acceptance bounds at independent pair level and compare the exact native photometry against the sealed offline endpoints.")
          if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
    assert sum("additionalEvidenceV109" in row for row in axes)==1
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V109_ADDENDUM",axes=axes,
                  previousLedgerSha256=OLD["rendiconto-v108.json"],knowledgeSha256=saved)
    write(root/"rendiconto-v109.json",ledger)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
