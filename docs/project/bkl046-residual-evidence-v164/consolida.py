"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Primary2048-budget-precisione-v1.zip"
prior_archive = "7022ee7bcac9bd89bf875a718b125622541e50fafe62ea97380926603d4a30c8"
prior_knowledge = "fc6eeee84a61c4bb493c37adc7c199428e49b0c5c8370c36c506965f1fcfa538"
prior_ledger = "6b5d793984550f65e2748c750b9ac53991219650ac9bd0bd5c8dc2c539da5fbd"


def digest(raw):
    return sha256(raw).hexdigest()


def keep(path, content):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(content)
    assert path.read_bytes() == content


def put(filename, data):
    raw = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()
    keep(root/filename, raw)
    return digest(raw)


def main():
    parent_name = "BKL046-Primary2048-effetti-selettori-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v163.json")
        ledger = archive.read("rendiconto-v163.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    subset = result["cohorts"]["impossibleWith24Bits"]
    assert subset["size"] == 173 and result["originalFailuresPreserved"] == 580
    assert subset["minimumExtraGridBits"] == dict(zip(map(str,range(1,8)),(77,54,20,10,8,3,1)))
    assert subset["upstream"] == {"bothFail": 84, "bothPass": 88, "onlyNominalPasses": 1}
    assert subset["originalEncodedGeometryPasses"] == 173
    assert all(m["binary53CertifiedStablePass"] + m["binary53CertifiedStableFailure"] == 173
               for m in subset["byModel"].values())
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v164.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V164", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, precisionOnlyLimit=subset["upstream"],
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV164"] = report
            item["nextScientificStepV164"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V164_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v164.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v164.json", "rendiconto-v164.json")
    files = {key: (root/key).read_bytes() for key in names}
    local = root/name
    if not local.exists():
        with ZipFile(local, "x", ZIP_DEFLATED) as archive:
            for key, value in files.items():
                archive.writestr(key, value)
    archive_raw = local.read_bytes()
    keep(mirror/name, archive_raw)
    for path in (local, mirror/name):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files)
            assert all(archive.read(key) == value for key, value in files.items())
    summary = dict(reportSha256=report, archiveSha256=digest(archive_raw), files=len(files),
                   HReadback=True, KHostedVolumeReadback=True, byteIdenticalReplay=True,
                   scientificClosures=0)
    put("custodia.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
