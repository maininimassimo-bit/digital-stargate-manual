"""Append the held-out pair test to the BKL-046 knowledge chain."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PREVIOUS={"conoscenza-v107.json":"9c9c8f549571cee18c8665fd79caea25980717fdbdaeccad24c0c0957573eab4",
          "rendiconto-v107.json":"d299d1c0ca432805ab332c2570a3f43d100a63c8dd89a5e31e1054d018405b4e"}
EVIDENCE={"ccdScaleReportSha256":"62db2a93333031b711729e51aed537e0f23f7c096dc0bc34fef0dad2249038b9",
          "pairHoldoutReportSha256":"9925791602bcab48569a5b8dca9acae6fd6888149bd4b57a4d612b78958bb861",
          "pairHoldoutDetailsSha256":"ef6a92e7901bd3c8bff93cc567c2d50f5834620ab20fc70c831eb0659763a149"}


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw=path.read_bytes()
    assert digest(raw)==pin
    return json.loads(raw)


def write(path, result):
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as out:
        out.write(raw)
    assert path.read_bytes()==raw
    return digest(raw)


def main(root, previous, mirror, ccd):
    for archive in (previous/mirror.name,mirror):
        with ZipFile(archive) as zipped:
            for name,pin in PREVIOUS.items():
                assert digest(zipped.read(name))==pin
    prior=read(previous/"conoscenza-v107.json",PREVIOUS["conoscenza-v107.json"])
    ledger=read(previous/"rendiconto-v107.json",PREVIOUS["rendiconto-v107.json"])
    assert ledger["knowledgeSha256"]==PREVIOUS["conoscenza-v107.json"]
    assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    assert all(row["open"] for row in ledger["axes"])
    assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
    assert digest((root/"riscontro.json").read_bytes())==EVIDENCE["pairHoldoutDetailsSha256"]
    original=read(ccd/"riepilogo.json",EVIDENCE["ccdScaleReportSha256"])
    current=read(root/"riepilogo.json",EVIDENCE["pairHoldoutReportSha256"])
    assert not original["scientificClosure"] and not current["scientificClosure"]
    assert current["aggregateDescriptive"]["counts"]["otherPairs"]["twoSigma"]==611
    assert sum(row["stars"] for row in current["fields"])==692
    result={"schema":"BKL046_KNOWLEDGE_ADDENDUM_V108","parentSha256":PREVIOUS["conoscenza-v107.json"],
            "baseVersion":prior["baseVersion"],"baseDeliverySha256":prior["baseDeliverySha256"],
            "axis":"NOISE_FLUX/3","evidence":EVIDENCE,"heldOutPairs":current["fields"],
            "scope":"Four independent run pairs from 2013, local scaling within each pair, no native closure.",
            "finalKnowledgeAccepted":False,"scientificClosures":0}
    pin=write(root/"conoscenza-v108.json",result)
    axes=[dict(row,additionalEvidenceV108=EVIDENCE,
         nextScientificStepV108="Freeze acceptance at the exposure-pair level with further independent fields, and qualify exact native reception after R4 admission.")
          if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
    assert sum("additionalEvidenceV108" in row for row in axes)==1
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V108_ADDENDUM",axes=axes,
                  previousLedgerSha256=PREVIOUS["rendiconto-v107.json"],knowledgeSha256=pin)
    write(root/"rendiconto-v108.json",ledger)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
