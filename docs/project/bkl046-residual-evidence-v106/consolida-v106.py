"""Link the Gaia sensitivity and prospective field trial to knowledge v105."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PREVIOUS = {
    "conoscenza-v105.json": "6b053faa970ee56313b939985e67c4343266e02f6f893e468a532e18ab9c0fdd",
    "rendiconto-v105.json": "c6fa9aa45500269e129de4affec741ee509cdcb74bc7b3512a7b1be072793188",
}
PROSPECTIVE = "836db0abcb3f8a0ba51279543dd9dfd11e11ff9ac8e9a6924a22cba381ff694e"
COHORT_COUNT = 1948
AXIS = "NOISE_FLUX/3"


def digest(raw):
    return sha256(raw).hexdigest()


def data(item):
    return (json.dumps(item, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def put(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw


def chosen(summary):
    return [r for r in summary["rows"] if r["aperture"]==7 and r["budget"]==4]


def main(root, previous, mirror_previous, prospective):
    old = {}
    for name, pin in PREVIOUS.items():
        raw = (previous/name).read_bytes()
        assert digest(raw)==pin
        old[name]=json.loads(raw)
    for location in (previous/mirror_previous.name,mirror_previous):
        with ZipFile(location) as archive:
            assert all(digest(archive.read(name))==pin for name,pin in PREVIOUS.items())
    prior=old["conoscenza-v105.json"]
    ledger=old["rendiconto-v105.json"]
    assert ledger["knowledgeSha256"]==PREVIOUS["conoscenza-v105.json"]
    assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    assert all(row["open"] for row in ledger["axes"])
    assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
    baseline=(prospective/"riepilogo.json").read_bytes()
    assert digest(baseline)==PROSPECTIVE
    matched=(root/"confronto.json").read_bytes()
    report=json.loads(matched)
    assert report["scientificClosure"] is False
    reduced=chosen(report)
    source=chosen(json.loads(baseline))
    assert len(source)==len(reduced)==4 and sum(row["scored"] for row in source)==COHORT_COUNT
    count=sum(row["sameTiles"] for row in reduced)
    assert count==1791
    pins={"prospectiveSummarySha256":PROSPECTIVE,
          "matchedGaiaReportSha256":digest(matched),
          "cataloguesSha256":digest((root/"cataloghi.json").read_bytes())}
    assert report["protocolSha256"]==digest((root/"protocollo.json").read_bytes())
    current={"schema":"BKL046_KNOWLEDGE_ADDENDUM_V106",
             "parentSha256":PREVIOUS["conoscenza-v105.json"],"baseVersion":prior["baseVersion"],
             "baseDeliverySha256":prior["baseDeliverySha256"],"axis":AXIS,
             "pins":pins,"prospectiveSevenBySeven":source,"matchedGaiaSevenBySeven":reduced,
             "matchedTiles":count,"scientificClosure":False,"finalKnowledgeAccepted":False,
             "limitation":"Four fields in 2013. Mask sensitivity uses the same data; native execution and application-image acceptance remain open."}
    raw=data(current)
    axes=[dict(row,additionalEvidenceV106=pins,
          nextScientificStepV106="Verify transfer on application images and across epochs, then run the exact independently reviewed native test after R4 admission.")
          if row["id"]==AXIS else row for row in ledger["axes"]]
    assert sum("additionalEvidenceV106" in row for row in axes)==1
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V106_ADDENDUM",axes=axes,
                  previousLedgerSha256=PREVIOUS["rendiconto-v105.json"],knowledgeSha256=digest(raw))
    put(root/"conoscenza-v106.json",raw)
    put(root/"rendiconto-v106.json",data(ledger))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
