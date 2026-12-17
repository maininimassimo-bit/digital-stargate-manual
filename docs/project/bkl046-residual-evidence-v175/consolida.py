"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-R4-cattura-isolata-v1.zip"
prior_archive = "7e4437168e404331a16ba92fd51f4a38b60a550412a59b5178d561e2b8388187"
prior_knowledge = "bba45b80a78e50e5a1a146f86547525ae62a19dd721f55d3c1cb25123335572a"
prior_ledger = "fd6389e32c36a6b5abf6763d3394609982ad349f99f0c70a91c47da2651ea0b3"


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
    parent_name = "BKL046-Drizzle-R4-processi-isolati-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v174.json")
        ledger = archive.read("rendiconto-v174.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["canonicalRegistryAccessed"]
    assert not result["pixInsightStarted"] and result["dataOrigin"] == "synthetic"
    assert digest(protocol) == result["protocolSha256"]
    spec = json.loads(protocol)
    assert digest((root/"guardian.py").read_bytes()) == spec["guardianHarnessSha256"]
    assert digest((root/"figlio.cjs").read_bytes()) == spec["syntheticNodeChildSha256"]
    assert digest((root/"fixture-descriptor.json").read_bytes()) == spec["mockDescriptorSha256"]
    rows = result["results"]
    assert rows["success"]["release"] and rows["success"]["linkedPlanes"] == 16
    assert rows["failed-child"]["retained"] and rows["failed-child"]["linkedPlanes"] == 2
    assert all(row["osOriginalWasNode"] for row in rows.values())
    samples = tuple(sorted(p.relative_to(root).as_posix() for p in (root/"prova").rglob("*")
                           if p.is_file() and p.suffix != ".lock"))
    repeat = tuple(sorted(p.relative_to(root).as_posix() for p in (root/"replay").rglob("*")
                          if p.is_file() and p.suffix != ".lock"))
    assert len(samples) == len(repeat)
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v175.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V175", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, isolatedR4NodeScenarios=2, isolatedR4Releases=1, linkedSyntheticPlanes=18, canonicalRegistryAccessed=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV175"] = report
            item["nextScientificStepV175"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V175_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v175.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v175.json", "rendiconto-v175.json", "guardian.py", "figlio.cjs", "fixture-descriptor.json", *samples)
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
