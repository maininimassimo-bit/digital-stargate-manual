"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-R4-FD3-v1.zip"
prior_archive = "6374985cfb9853ed38bd0d5d08adf2741c6453a644b3adda0e57de1e3369c35d"
prior_knowledge = "d174cc14777f238cda25384f79b68c456980cd9434a909449a3210a65fb93e6f"
prior_ledger = "457ea2df97138f46c3dcfa86221c71ed3e816a19d3990b51d5cd46a4eddae7c0"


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
    parent_name = "BKL046-Drizzle-R4-cattura-isolata-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v175.json")
        ledger = archive.read("rendiconto-v175.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["scientificClosures"] == 0 and not result["pixInsightStarted"]
    assert not result["nativeAdmissionRequested"] and not result["canonicalRegistryAccessed"]
    spec = json.loads(protocol)
    for entry, pin in spec["components"].items():
        assert digest((root/entry).read_bytes()) == pin
    rows = {r["scenario"]:r for r in result["cases"]}
    assert set(rows) == set(spec["scenarios"])
    assert rows["success"]["descriptorBindingVerified"] and rows["success"]["released"]
    assert all(r["originalRecordsPreserved"] and r["earlyReleaseRejected"] for r in rows.values())
    assert all(r["exitCode"] == 3 and not r["released"] for k,r in rows.items() if k != "success")
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v176.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V176", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, isolatedR4FD3Scenarios=4, exactReviewInputSha256=spec["components"]["review-input.json"], canonicalRegistryAccessed=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV176"] = report
            item["nextScientificStepV176"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V176_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v176.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v176.json", "rendiconto-v176.json", *spec["components"])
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
