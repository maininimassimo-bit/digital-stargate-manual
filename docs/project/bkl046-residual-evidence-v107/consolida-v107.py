"""Extend the BKL-046 ledger with the first stellar-photometry application check."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PINS={
 "conoscenza-v106.json":"e97038be1b862709f60ad5303b7ce49a04d2714d2c1c1879bd8944a1019c01dd",
 "rendiconto-v106.json":"3409e48e9d89f0aed230af1b3dc937c9f97e2aae9bbc7a9efd65613d56c1ab3f",
 "epocheA":"c1cd6f898d178c14dfa8d447a1d8affd8eaef3e31e5f6572c84a6dfc975b3025",
 "epocheB":"0e42fff300fb01fb9c9abe8b615a880516747f7db22b4ccd73dcab82386bd0ad",
 "application":"386b0113f699c7e85906abbd30688a67eb5d85076645b27f5baa7aa079b88e15",
 "audit":"0cb1d8dc26ac17dbcf66cf2b621310dc3e9e7b3190299c4f90ad46232363a2d2"
}
AXIS="NOISE_FLUX/3"


def pin(raw):
    return sha256(raw).hexdigest()


def load(path, expected):
    raw=path.read_bytes()
    assert pin(raw)==expected, path
    return json.loads(raw)


def save(path, obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main(root, previous, previous_h, epoch):
    names=("conoscenza-v106.json","rendiconto-v106.json")
    for location in (previous/previous_h.name, previous_h):
        with ZipFile(location) as archive:
            assert all(pin(archive.read(name))==PINS[name] for name in names)
    knowledge,ledger=[load(previous/name,PINS[name]) for name in names]
    assert ledger["knowledgeSha256"]==PINS[names[0]]
    assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    assert all(row["open"] for row in ledger["axes"])
    assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
    early=load(epoch/"riepilogo.json",PINS["epocheA"])
    reverse=load(epoch/"inversione.json",PINS["epocheB"])
    photo=load(root/"riepilogo.json",PINS["application"])
    audited=load(root/"verifica.json",PINS["audit"])
    assert not any(report["scientificClosure"] for report in (early,reverse,photo,audited))
    assert audited["stellarComparisons"]==692 and audited["withinTwoSigma"]=={"local":8,"transferred":4}
    assert sum(row["scored"] for row in early["rows"] if row["aperture"]==7 and row["budget"]==4)==103
    assert sum(row["scored"] for row in reverse["rows"])==1948
    links={key:PINS[key] for key in ("epocheA","epocheB","application","audit")}
    result={"schema":"BKL046_KNOWLEDGE_ADDENDUM_V107","parentSha256":PINS[names[0]],
            "baseVersion":knowledge["baseVersion"],"baseDeliverySha256":knowledge["baseDeliverySha256"],
            "axis":AXIS,"summaryPins":links,"stellarApplication":audited,
            "scope":"Empirical application to paired star apertures. Background variance is only one uncertainty component.",
            "finalKnowledgeAccepted":False,"scientificClosures":0}
    saved=save(root/"conoscenza-v107.json",result)
    axes=[dict(row,additionalEvidenceV107=links,
          nextScientificStepV107="Separate source noise and repeat-exposure systematics, freeze application acceptance endpoints and verify natively after exact review and R4 admission.")
          if row["id"]==AXIS else row for row in ledger["axes"]]
    assert sum("additionalEvidenceV107" in row for row in axes)==1
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V107_ADDENDUM",axes=axes,
                  previousLedgerSha256=PINS[names[1]],knowledgeSha256=saved)
    save(root/"rendiconto-v107.json",ledger)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
