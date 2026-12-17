"""Verify the replay and bind this checkpoint to the complete residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
name = "BKL046-Drizzle-layout-finestra-v1.zip"
prior_archive = "dc7a7277f86eab294e490ad7ea24ec7a619e0e6fd21bf6919281efe28535e7b8"
prior_knowledge = "72ebb34d92c2c973034906d2b380d74f644413d3c3940a837d2335f32664ce29"
prior_ledger = "1ef958be3204c6c1dae1af3dc0eb8695c48e2aaa93b558a431d8670b4cba15ed"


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
    parent_name = "BKL046-Drizzle-client-endpoint-v1.zip"
    for parent in (previous/parent_name, mirror/parent_name):
        assert digest(parent.read_bytes()) == prior_archive
    with ZipFile(previous/parent_name) as archive:
        base = archive.read("conoscenza-v186.json")
        ledger = archive.read("rendiconto-v186.json")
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
    assert result["actualWindowsAndProcesses"] and result["layoutReceiptSynthetic"]
    spec = json.loads(protocol)
    assert digest(protocol) == result["protocolSha256"]
    assert all(digest((root/leaf).read_bytes()) == pin for leaf,pin in spec["files"].items())
    rows = result["scenarios"]
    assert rows["success"]["captured"] and rows["success"]["normalCloseObserved"] and rows["success"]["released"]
    assert all(row["retained"] and not row["captured"] and not row["normalCloseObserved"]
               for case,row in rows.items() if case != "success")
    samples = tuple(sorted(p.relative_to(root).as_posix() for p in
                    list((root/"prova").rglob("*.json"))+list((root/"fixture-prova-success").iterdir())
                    if p.is_file()))
    assert (root/"fixture-prova-success/layout.f32le").read_bytes() == (
            root/"fixture-replay-success/layout.f32le").read_bytes()
    for instance in ("prova","replay"):
        assert (root/f"fixture-{instance}-success/capture.bmp").read_bytes().startswith(b"BM")
    report = digest(raw)
    axes = json.loads(protocol)["axes"]
    knowledge = put("conoscenza-v187.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V187", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=prior_knowledge,
        axes=axes, reportSha256=report, layoutWindowScenarios=3, ownedWindowsWitnessVerified=True, nativeEndpointQualified=False,
        impossibleWithinObservedExponents=173, originalFailuresPreserved=580,
        nativeRealizabilityVerified=False, precisionModeOnInstalledRuntimeVerified=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in axes:
            item["additionalEvidenceV187"] = report
            item["nextScientificStepV187"] = ("Compare input conversion and subtraction before output storage as separate factors. "
                "Require exact review and admission for any native test. "
                "Retain all observed outcomes pending a native reproducible qualification.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V187_ADDENDUM",
                  previousLedgerSha256=prior_ledger, knowledgeSha256=knowledge)
    put("rendiconto-v187.json", ledger)
    names = ("README.md", "protocollo.json", "riepilogo.json", "consolida.py",
             "conoscenza-v187.json", "rendiconto-v187.json", "misura.py", *spec["files"], *samples)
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
