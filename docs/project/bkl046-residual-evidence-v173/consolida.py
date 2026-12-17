"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-centering-integrato-v1.zip"
prior_archive = "a33de79c90eebefec8fa5c1611e6a0e3f94b0ce40e5e9dd71298112b207db35c"
prior_knowledge = "c40d158b728116e22357a50c1d40efeafcadec8ade2e480bef8c3e1857e944aa"
prior_ledger = "0e6b567e30a36a8d83913bb336ed5e5e96e687519686016261bbd27b7ab89f30"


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
    parent_name = "BKL046-Drizzle-centering-capture-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v172.json")
        ledger = archive.read("rendiconto-v172.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["activeReservationVerified"]
    assert digest(protocol) == result["protocolSha256"]
    rows = result["scenarioResults"]
    assert rows["retained"]["classification"] == "RETAINED_THROUGH_OBSERVABLE"
    assert rows["collapsed"]["classification"] == "COLLAPSED_THROUGH_OBSERVABLE"
    assert rows["bad-plane"]["classification"] == "INCOMPLETE_NOT_CLASSIFIED"
    assert sum(r["verifiedPlaneLinks"] for r in rows.values()) == 34
    in_replay = {p.relative_to(root/"replay").as_posix() for p in (root/"replay").rglob("*") if p.is_file()}
    samples = tuple(sorted(p.relative_to(root).as_posix() for p in (root/"prova").rglob("*") if p.is_file()))
    assert len(samples) == 1 + result["physicalFiles"] == 133
    assert {path.removeprefix("prova/") for path in samples} == in_replay
    assert all((root/path).read_bytes() == (root/"replay"/path.removeprefix("prova/")).read_bytes()
               for path in samples)
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v173.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V173", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, integratedDiskScenarios=3, verifiedPlaneLinks=34, activeReservationVerified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV173"] = report
            item["nextScientificStepV173"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V173_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v173.json", ledger)
    names = ("README.md", "protocollo.json", "simula.cjs", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v173.json", "rendiconto-v173.json", *samples)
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
