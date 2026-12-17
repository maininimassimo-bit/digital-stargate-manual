"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-parent-FD3-v1.zip"
prior_archive = "dfaf68531690b82fef5ca17879f2cb0dff59fd7158566fd58b15509592222bde"
prior_knowledge = "f807571f9fe096c9e11a1516fc0f79a7c6aae4e4ae0e1e73e6bf1bc63b3da65c"
prior_ledger = "33f553f88cac936660a6ab2885bf359885f19a5b92b383823bc8e34d06c3e79d"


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
    parent_name = "BKL046-Drizzle-operatore-unico-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v216.json")
        ledger = archive.read("rendiconto-v216.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and result["parentExitDigestVerified"]
    assert result["installedAdapter"] and result["guardianActualIsolated"] and result["authorityAndReceiptFixture"]
    rows = result["scenarios"]
    assert len(rows) == 4 and rows["success"] == "released"
    assert all(case == "retained" for key,case in rows.items() if key != "success")
    for leaf,pin in json.loads(protocol)["pins"].items():
        assert digest((root/leaf).read_bytes()) == pin
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v217.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V217", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, originalParentFd3Scenarios=4, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV217"] = report
            item["nextScientificStepV217"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V217_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v217.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v217.json", "rendiconto-v217.json", "parent_host.py", "misura.cjs", "testimone.py", "guardian.py")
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
