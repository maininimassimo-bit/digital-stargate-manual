"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Primary2048-vincoli-condivisi-v1.zip"
prior_archive = "b1c06ae9329810dad1560d361f924cf4394e54ab07be6f66f2918a3c90422b23"
prior_knowledge = "41c4f2280722a999fc9ad344e03d431615a1fa08ad70eff9afbd697226dd50b5"
prior_ledger = "5d24ef3f15730827165d6310feb30dd9bfc54ae0d7f231d7970bb78da52ac6f2"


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
    parent_name = "BKL046-Stream34-riscontro-operativo-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v161.json")
        ledger = archive.read("rendiconto-v161.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    assert result["historicalFailures"] == 580 and result["allHistoricalFailuresUnchanged"]
    assert result["individuallyImpossible"] == 173 and result["individuallyFeasible"] == 407
    assert result["all407SimultaneouslyFeasible"] and result["groups"] == 353
    assert result["simultaneouslyFeasibleGroupsByUlpBudget"] == {"0": 0, "1": 350, "2": 353, "3": 353}
    assert result["newNativeRuns"] == result["scientificClosures"] == 0
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v162.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V162", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, simultaneousWithinObservedExponents=407,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, passingEndpointsReverified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV162"] = report
            item["nextScientificStepV162"] = ("Map counterfactual sample movements to other selectors "
                "that share those samples and audit the existing passing endpoints before attributing "
                "failure or repair to any output representation.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V162_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v162.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v162.json", "rendiconto-v162.json")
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
