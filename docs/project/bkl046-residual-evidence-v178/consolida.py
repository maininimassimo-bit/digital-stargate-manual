"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-trasporto-esclusivo-v1.zip"
prior_archive = "c294ab93073b3608b774e6d261bacd32eaf2463d612664ed573be95e23e88cb1"
prior_knowledge = "99bad855724e12dd0d45222d53a71e2b7270b7d253befc494f9c400ff4fbb66f"
prior_ledger = "bf8487cd1ea853bd24721bc7ca1e1cb3cf5288d70be4bc482ec1a1eac2881fd5"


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
    parent_name = "BKL046-Drizzle-PJSR-adapter-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v177.json")
        ledger = archive.read("rendiconto-v177.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and result["authoritySource"] == "isolated fixture"
    assert result["realWindowsPipes"] and result["genuineFileWriteReadback"]
    spec = json.loads(protocol)
    assert digest((root/"transport.cjs").read_bytes()) == result["transportSha256"]
    rows = result["results"]
    assert len(rows) == spec["cases"] == 9
    assert rows["success"]["exitCode"] == 0 and rows["success"]["acknowledgedFrames"] == 4
    assert all(row["exitCode"] == 3 for name,row in rows.items() if name != "success")
    assert rows["existing-target"]["existingOutputPreserved"]
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v178.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V178", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, drizzlePipeScenarios=9, drizzleTransportSha256=result["transportSha256"], liveAuthorityQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV178"] = report
            item["nextScientificStepV178"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V178_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v178.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v178.json", "rendiconto-v178.json", "transport.cjs", "test_transport.cjs")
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
