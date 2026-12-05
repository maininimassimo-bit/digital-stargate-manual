"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-centering-classifier-v1.zip"
prior_archive = "c5dd38531d63d827b68fdcbd876d24e460c75d3575aa66629e966a751764a211"
prior_knowledge = "0293f8d87dec150aa38af84ea5382a93aa8ecb2899669f6423f45cf4116fcf41"
prior_ledger = "a82218e2467687314d2ea878067e112753ddb38cab45c72a91e9fb01bfd2e0a8"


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
    parent_name = "BKL046-Drizzle-centering-reader-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v167.json")
        ledger = archive.read("rendiconto-v167.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["protocolSha256"] == digest(protocol)
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["nativeCaptureAdapterQualified"]
    tests = json.loads(protocol)["expectedFixtureOutcomes"]
    outcomes = result["scenarioResults"]
    assert result["simulated"] and result["scenarioCount"] == len(tests) == 12
    assert {k:v["classification"] for k,v in outcomes.items()} == tests
    verified = {}
    for scenario in sorted(tests):
        files = sorted((root/scenario).iterdir())
        assert len(files) == 17
        assert {p.name for p in files} == {p.name for p in (root/"replay"/scenario).iterdir()}
        for source in files:
            data = source.read_bytes()
            assert data == (root/"replay"/scenario/source.name).read_bytes()
            verified[f"{scenario}/{source.name}"] = digest(data)
    assert len(verified) == 204
    put("fixture-pins.json",verified)
    fixtures = {"fixture-pins.json":digest((root/"fixture-pins.json").read_bytes())}
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v168.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V168", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, centeredReaderFixtureSha256=result["fixtureManifestSha256"], verifiedSimulatedScenarios=12, verifiedFixtureFiles=204,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV168"] = report
            item["nextScientificStepV168"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V168_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v168.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v168.json", "rendiconto-v168.json", *sorted(fixtures))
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
