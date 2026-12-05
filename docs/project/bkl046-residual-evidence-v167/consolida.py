"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-centering-reader-v1.zip"
prior_archive = "86c57536aac79bc0e0c2e0707ddbbed7922d7d1d2f942e95b5900a055280013d"
prior_knowledge = "3ae16bfa1af10ff8ca1f21086c2f5a85148899c70ecfa98d3caf8257578cd0fe"
prior_ledger = "75643f44dce862ce2028d46c45f0c20e3dd8e1db4d663a26a4a359a801a1335e"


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
    parent_name = "BKL046-Drizzle-interfaccia-precisione-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v166.json")
        ledger = archive.read("rendiconto-v166.json")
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
    assert not result["nativeAdmissionRequested"] and not result["actualReadPrecisionMeasured"]
    assert result["arms"] == 8 and result["centersVerified"] == 6 == 4 + 2
    assert result["distinguishingSignatures"] == 4
    manifest = (root/"fixture.json").read_bytes()
    assert digest(manifest) == result["fixtureManifestSha256"]
    kit = json.loads(manifest)
    assert kit["pathsStillRelative"] and not kit["manifestCanLaunch"]
    fixtures = {"fixture.json": digest(manifest)}
    for arm in kit["arms"]:
        for file_key,pin_key in (("sourceFile","sourceSha256"),("sidecarTemplate","sidecarTemplateSha256")):
            fixtures[arm[file_key]] = arm[pin_key]
    assert len(fixtures) == 13
    for fixture,pin in fixtures.items():
        data = (root/fixture).read_bytes()
        assert digest(data) == pin and data == (root/"replay"/fixture).read_bytes()
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v167.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V167", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, centeredReaderFixtureSha256=result["fixtureManifestSha256"], offlineDiagnosticArms=8,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV167"] = report
            item["nextScientificStepV167"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V167_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v167.json", ledger)
    names = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
             "conoscenza-v167.json", "rendiconto-v167.json", *sorted(fixtures))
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
