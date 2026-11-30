"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "8a67c8be5759776b25659a8a02691be9a86a6e4b8008771190dbe740f58bd1c6"
previous_knowledge = "f82803b1085173b8966e4240813888da5ba098455ea8fe432592fbfd4c4de999"
previous_ledger = "191c7e904c55b97017938499218a4dabf76fd65dc554c1ba5c709d8ef459589b"
previous_name = "BKL046-IC1805-maschera-ausiliaria-v1.zip"
archive_name = "BKL046-IC1805-maschera-sensibilita-v1.zip"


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


def check_report(report, protocol):
    assert report["scientificClosures"] == report["nativeExecutions"] == 0
    assert report["independentFields"] == 1 and report["baselineTrialsReplayed"] == 504
    assert len(report["trials"]) == 3528
    seen = set()
    by_height = {}
    for peak in protocol["auxiliaryPeaksADU"]:
        subset = [r for r in report["trials"] if r["auxiliaryPeakADU"] == peak]
        assert len(subset) == 504
        measured = [r for r in subset if r["state"] == "MEASURED"]
        by_height[peak] = (sum(r["missed"] < r["contaminated"] for r in subset), len(measured),
            sum(r["models"]["plane"]["adaptive"]["passed"] for r in measured),
            sum(r["models"]["plane"]["fixed"]["passed"] for r in measured))
        for row in subset:
            identifier = (peak, row["profile"], *row["science"])
            assert identifier not in seen
            seen.add(identifier)
            assert 0 <= row["missed"] <= row["contaminated"] <= 192
            assert 0 <= row["excluded"] <= 192
            for modes in row.get("models", {}).values():
                for data in modes.values():
                    assert data["passed"] == (max(abs(data["relativeFluxError"]), data["relativeL2"]) <= .05)
    assert by_height[2] == (0, 504, 0, 0)
    assert by_height[8] == (337, 432, 20, 23)
    assert by_height[128] == (432, 432, 16, 144)
    top = report["summary"]["128"]
    assert top["broadCenter"]["detectAny"] == 0
    assert top["shortCenter"]["completeExclusion"] == 72
    assert top["shortLeft"]["states"] == {"INSUFFICIENT_SPATIAL_SUPPORT": 72}


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v153.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v153.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v153.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v153.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", protocol["previousReport"])
    checked(previous / "protocollo.json", protocol["previousProtocol"])
    checked(previous / "misura.py", protocol["previousScript"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report, protocol)
    report_sha = digest(raw)
    put("sintesi.json", dict(reportSha256=report_sha, protocolSha256=report["protocolSha256"],
        baselineTrialsReplayed=504, summaries=report["summary"], scientificClosures=0))
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v154.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V154", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, auxiliaryPeaksADU=protocol["auxiliaryPeaksADU"], trials=3528, matchedBaselineTrials=504,
        independentPhysicalFields=1, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV154"] = report_sha
            axis["nextScientificStepV154"] = (
                "Use independent tracer morphology to distinguish broad structure from the fitted background. "
                "Test its transfer and the adaptive-mask response before a native experiment.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V154_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v154.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v154.json", "rendiconto-v154.json", "sintesi.json")}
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
