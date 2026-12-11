"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "f401d1b96045b85efebb2cc1e841b78bfc97fa47ff362f0ff214f3abba651647"
previous_knowledge = "c64abff2ad1e7630bd056dcd22398aba69aca1156aa6733e8beb178f83a1c09b"
previous_ledger = "40286587870349d829a8531de2cd93975f6d50f8a8599c8643b6236350d83519"
previous_name = "BKL046-IC1805-maschera-sensibilita-v1.zip"
archive_name = "BKL046-IC1805-maschera-IGAPS-v1.zip"


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected, path
    return raw


def write_new(path, raw):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(raw)
    assert path.read_bytes() == raw


def put(name, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    write_new(root / name, raw)
    return digest(raw)


def check_report(report):
    assert report["scientificClosures"] == report["nativeExecutions"] == 0
    assert report["totalCells"] == 192
    assert report["cellsWithPairedCoverage"] == 55 and report["unmeasuredCells"] == 137
    all_cells = set()
    for name, exposure in report["exposures"].items():
        expected = 19 if name.startswith("0842") else 18
        assert exposure["commonCells"] == expected
        h, hr = (exposure["modes"][key] for key in ("halpha", "continuum"))
        expected_common = 4 if name.startswith("0857") else 5
        assert h["same"] == hr["same"] == expected_common
        assert h["maskSizeEach"] == hr["maskSizeEach"] == [5, 5]
        h_cells = {(r["x"], r["y"]): r for r in h["samplesByCell"]}
        hr_cells = {(r["x"], r["y"]): r for r in hr["samplesByCell"]}
        assert h_cells.keys() == hr_cells.keys()
        assert all(item["commonSamples"] >= 40 for item in h_cells.values())
        assert all(h_cells[c]["flags"] == hr_cells[c]["flags"] for c in h_cells)
        assert all_cells.isdisjoint(h_cells)
        all_cells.update(h_cells)
    assert len(all_cells) == 55 and min(x for x, _ in all_cells) >= 2
    for mode in report["models"].values():
        assert (mode["possibleExcluded"], mode["confirmedExcluded"]) == (16, 14)
        assert mode["supportedClean"]["cleanCells"] == 39 and not mode["supportedClean"]["sufficient"]
        assert mode["optimisticKnownSupport"]["cleanCells"] == 41 and not mode["optimisticKnownSupport"]["sufficient"]
        assert mode["unsupportedIfOtherCellsAssumedClean"]["sufficient"]


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v154.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v154.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v154.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v154.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", "ebed426f593976a9ada594d1e07e7d9b5b7ad881e743a10626ab467f7556245a")
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v155.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V155", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, pairedCoverageCells=55, unsupportedCells=137,
        independentAuxiliaryMaskFullGridQualified=False, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV155"] = report_sha
            axis["nextScientificStepV155"] = (
                "Seek paired intensity coverage for the missing science cells, specifically the original left edge. "
                "Keep unknown coverage distinct from clean pixels and validate the tracer in common support.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V155_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v155.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v155.json", "rendiconto-v155.json")}
    local, target = root / archive_name, mirror / archive_name
    if not local.exists():
        with ZipFile(local, "x", ZIP_DEFLATED) as archive:
            for name, content in files.items():
                archive.writestr(name, content)
    raw = local.read_bytes()
    write_new(target, raw)
    for path in (local, target):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files)
            assert all(archive.read(name) == content for name, content in files.items())
    receipt = dict(reportSha256=report_sha, archiveSha256=digest(raw), files=len(files),
                   byteIdenticalReplay=True, HReadback=True, KHostedVolumeReadback=True, scientificClosures=0)
    put("custodia.json", receipt)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
