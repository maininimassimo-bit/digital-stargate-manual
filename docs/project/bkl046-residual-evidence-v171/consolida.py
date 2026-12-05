"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-centering-worker-v1.zip"
prior_archive = "84907092e9b68b02f1e84d48019fa8cb231bebdd49d8a7052fcdfe5dfd30b05e"
prior_knowledge = "0feb32fdaa19ab0b7ea07f0518737d6ffcac8a64fc6086c02ba78fb38cd42871"
prior_ledger = "c55549607db9abcb5357084ccd8e042aeabd330723be92af4bfd7126cc0ac227"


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
    parent_name = "BKL046-Drizzle-centering-binding-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v170.json")
        ledger = archive.read("rendiconto-v170.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["liveCustodyAdapterQualified"]
    spec = json.loads(protocol)
    assert spec["bindingSha256"] == result["bindingSha256"]
    assert digest((root/"worker.js").read_bytes()) == result["workerSha256"]
    rows = result["results"]
    assert len(rows) == 11 and rows["success"]["calls"] == 8 and rows["stop"]["calls"] == 1
    assert sum(r["state"] == "REFUSED_BEFORE_EXECUTION" and r["calls"] == 0 for r in rows.values()) == 4
    assert sum(r["state"] == "STOPPED_RETAINED_NO_RETRY" and r["calls"] == 1 for r in rows.values()) == 5
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v171.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V171", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, workerScenarios=11, workerSha256=result["workerSha256"], liveCustodyAdapterQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV171"] = report
            item["nextScientificStepV171"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V171_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v171.json", ledger)
    names = ("README.md", "protocollo.json", "worker.js", "test_worker.cjs", "riepilogo.json", "consolida.py",
             "conoscenza-v171.json", "rendiconto-v171.json")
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
