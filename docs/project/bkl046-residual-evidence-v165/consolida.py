"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Primary2048-selezione-precisione-v1.zip"
prior_archive = "ee85005857fb860cea41b5306162288460cec732a053077eb564e8eada23f18d"
prior_knowledge = "2e5d5a8504b8adf8bbf8ad3f97ffac95dc0932d7aa100bfcf884c71d59591880"
prior_ledger = "c91f86239f961c7c52d013dfa30e9a9107847091a8944dd7d86f5ad27d3a78ed"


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
    parent_name = "BKL046-Primary2048-budget-precisione-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v164.json")
        ledger = archive.read("rendiconto-v164.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    local_selection = (root/"selezione-locale.json").read_bytes()
    assert local_selection == (root/"replay"/"selezione-locale.json").read_bytes()
    assert digest(local_selection) == result["provenanceSHA256"]
    assert result["initialWitnesses"] == 580 and result["precisionLimitedWitnesses"] == 173
    assert result["selectedWitnesses"] == 9 and result["matchedNativeCases"] == 8
    assert sum(result["distinctInputsRehashedByRole"].values()) == 50
    assert len(result["chosenStrata"]) == 5
    assert result["newNativeExecutions"] == result["scientificClosures"] == 0
    assert not result["executionAuthorized"] and not result["admissionRequested"]
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v165.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V165", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, selectedWitnesses=9, selectedCases=8, diagnosticSelectionSha256=result["provenanceSHA256"],
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV165"] = report
            item["nextScientificStepV165"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V165_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v165.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v165.json", "rendiconto-v165.json", "selezione-locale.json")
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
