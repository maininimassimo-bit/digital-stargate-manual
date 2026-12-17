"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-PJSR-helper-handoff-v1.zip"
prior_archive = "9fa957e9553006efc339c128ef3342ff9a6ad79c65aa1d490f0b1615aeeca90f"
prior_knowledge = "d42153a8ccf72cbcb6bfcb6f8c7ddd7a65f055c0da9ba8632cfe62e3c289a47b"
prior_ledger = "71c53cf963f7d89e76f2ab760e1876913fdb97d971265a906b9cf9be71379d57"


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
    parent_name = "BKL046-Drizzle-helper-rendezvous-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v189.json")
        ledger = archive.read("rendiconto-v189.json")
    assert digest(base) == prior_knowledge and digest(ledger) == prior_ledger
    base, ledger = json.loads(base), json.loads(ledger)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    raw = (root/"riepilogo.json").read_bytes()
    assert raw == (root/"replay"/"riepilogo.json").read_bytes()
    result = json.loads(raw)
    protocol = (root/"protocollo.json").read_bytes()
    assert result["nativeExecutions"] == result["scientificClosures"] == 0
    assert not result["admissionRequested"] and not result["executableReviewed"]
    assert result["simulatedPjsr"] and result["realLocalStorage"]
    spec = json.loads(protocol)
    assert digest((root/"smoke.js").read_bytes()) == spec["entrySha256"] == result["entrySha256"]
    assert digest((root/"test_smoke.cjs").read_bytes()) == spec["testSha256"]
    rows = result["scenarios"]
    assert len(rows) == 12 and rows["success"]["result"] == "LAYOUT_ONLY"
    assert all(case["result"] == "STOPPED" for name,case in rows.items() if name != "success")
    assert all(case["drizzleIntegrationCalls"] == 0 for case in rows.values())
    layout = bytes.fromhex("0000803f000000800000003e")
    for attempt in ("prova","replay"):
        assert (root/attempt/"success"/"layout.f32le").read_bytes() == layout
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v190.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V190", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, pjsrDynamicHandoffSimulatedScenarios=12, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV190"] = report
            item["nextScientificStepV190"] = ("Bind the exact production parent, endpoint and PixInsight process and qualify the native 12-byte terminal receipt. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V190_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v190.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v190.json", "rendiconto-v190.json", "smoke.js", "test_smoke.cjs", "prova/success/layout.f32le")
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
