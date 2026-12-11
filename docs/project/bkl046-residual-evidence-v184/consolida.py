"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-endpoint-layout-v1.zip"
prior_archive = "2c1baedd07a2c88490f37e4be285b69e276c5a88d79ad989375d3d4fa7bac4f2"
prior_knowledge = "edbcb9bd63fd2c3e43df1d16fc90d18f18033b39e8f12ed1154a4ad7df05573d"
prior_ledger = "cf9f9a7c509599230afb9b7f1a68fbdc44cf31b2c10255b81253392671b79375"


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
    parent_name = "BKL046-Drizzle-handoff-layout-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v183.json")
        ledger = archive.read("rendiconto-v183.json")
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
    assert result["actualWindowsProcesses"] and result["syntheticPeer"]
    assert digest(protocol) == result["protocolSha256"]
    spec = json.loads(protocol)
    assert digest((root/"endpoint.cjs").read_bytes()) == spec["endpointPin"]
    assert digest((root/"chain.cjs").read_bytes()) == spec["chainPin"]
    rows = result["scenarios"]
    assert set(rows) == set(spec["scenarios"]) and len(rows) == 4
    assert rows["valid"]["released"] and rows["valid"]["files"] == 1
    assert all(row["retained"] and not row["released"] and row["files"] == 0
               for name,row in rows.items() if name != "valid")
    samples = tuple(sorted(p.relative_to(root).as_posix() for p in (root/"prova").rglob("*")
                           if p.is_file() and p.suffix != ".lock"))
    assert len(samples) >= 20
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v184.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V184", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, layoutEndpointScenarios=4, layoutEndpointSha256=spec["endpointPin"], nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV184"] = report
            item["nextScientificStepV184"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V184_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v184.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v184.json", "rendiconto-v184.json", "misura.py", "endpoint.cjs", "chain.cjs", "authority.py", "guardian.py", *samples)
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
