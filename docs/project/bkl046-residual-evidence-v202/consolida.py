"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-endpoint-stdio-v1.zip"
prior_archive = "de9863599ac112cd2c7a173bef7347a93c2d09b191b9f6c073c1681edd00a965"
prior_knowledge = "f89b68e677945170a58ec34e210b38599faea59936ca19b83b360bde608f3ae5"
prior_ledger = "1e4cdf5b30ddb3c4e0850c2f1cea35f10731112186a3ea2519725a91be5b49c9"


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
    parent_name = "BKL046-Drizzle-R4-preboot-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v201.json")
        ledger = archive.read("rendiconto-v201.json")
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
    assert result["liveMailboxAuthority"] and result["actualR4Authority"] and result["bootBeforeHelper"] and result["realEndpointStdio"]
    rows = result["scenarios"]
    assert len(rows) == 4 and rows["success"]["mailboxAccepted"] and rows["success"]["isolatedRelease"]
    assert all(case["isolatedRetained"] and not case["closed"] for key,case in rows.items() if key != "success")
    assert not rows["stale-mailbox"]["mailboxAccepted"] and not rows["stale-mailbox"]["handoffVerified"]
    spec = json.loads(protocol)
    for component in ("endpoint", "mailbox", "guardian", "measure", "originalFixture", "fixture", "native_identity", "authorityServer"):
        leaf = spec["pins"][component]
        assert digest((root/leaf["path"]).read_bytes()) == leaf["sha256"]
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v202.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V202", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, endpointStdioR4IsolatedScenarios=4, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV202"] = report
            item["nextScientificStepV202"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V202_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v202.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v202.json", "rendiconto-v202.json", "endpoint.cjs", "mailbox.py", "guardian.py", "original.py", "testimone.py", "native_identity.py", "authority.py", "misura.py")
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
