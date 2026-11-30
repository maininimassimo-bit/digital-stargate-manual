"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-catena-supervisore-v1.zip"
prior_archive = "3008d743da809f8c404338b16384fa0791b77c6c47eea8bdc9544b5b1b61bea3"
prior_knowledge = "d6587718ab93c1fbb080477c735726f41e5aadc2ff272ec47b73206277535f74"
prior_ledger = "e7f1ca2e32e27f274ee428b817107460122409eec373cc377100bb5e36f573ca"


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
    parent_name = "BKL046-Drizzle-R4-uscita-helper-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v194.json")
        ledger = archive.read("rendiconto-v194.json")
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
    assert result["actualR4Authority"] and result["windowsIdentityObserved"]
    assert result["actualLayoutTransport"] and result["terminalReceiptSynthetic"]
    pos, neg = (result["scenarios"][key] for key in ("success", "changed-claim"))
    assert pos["captured"] and pos["closed"] and pos["isolatedRelease"]
    assert neg["isolatedRetained"] and not (neg["captured"] or neg["closed"] or neg["isolatedRelease"])
    spec = json.loads(protocol)
    for component in ("guardian", "measure", "originalFixture", "fixture", "helperFixture", "announce", "native_identity"):
        leaf = spec["pins"][component]
        assert digest((root/leaf["path"]).read_bytes()) == leaf["sha256"]
    for attempt in ("prova", "replay"):
        assert (root/f"fixture-{attempt}-success/output/layout.f32le").read_bytes().hex() == "0000803f000000800000003e"
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v195.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V195", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, isolatedSupervisorLifecycleScenarios=2, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV195"] = report
            item["nextScientificStepV195"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V195_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v195.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v195.json", "rendiconto-v195.json", "guardian.py", "original.py", "testimone.py", "native_identity.py", "fixture.cjs", "announce.cjs", "misura.py")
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
