"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, v146, mirror = map(Path, sys.argv[1:])
previous_archive = "b848e06378a18870b1c6a217a7777b2e425dcfd64051f91e7d43d2662d182eb2"
previous_knowledge = "9384647e701d8efce40cc8559dc4d4124dc9ce5188bd9c2b5a009290306521de"
previous_ledger = "af8acacb5bcbce590c6558db8090108b3eb0f53c94f35bd891abc2b90dc65d47"
previous_name = "BKL046-WFC3-LMC-WCS-epoca-indipendente-v1.zip"
archive_name = "BKL046-WFC3-LMC-WCS-headerlet-v1.zip"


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
    early, late = (report["exposures"][key] for key in ("iabj02a6q", "ifk901urq"))
    one, = early["gaiaHeaderlets"]
    two, alt = late["gaiaHeaderlets"]
    assert all(row["sameLabelAsPrimary"] for row in (one, two)) and not alt["sameLabelAsPrimary"]
    assert one["nMatches"] == early["trailer"]["xmatches"][0] == 450
    assert late["trailer"]["xmatches"] == [381, 381] and two["nMatches"] == 393
    assert early["trailer"]["fitRmsMas"] == [one["fitRmsMas"]]
    assert two["fitRmsMas"] != late["trailer"]["fitRmsMas"][0]
    assert all(exp["trailer"]["fallbackWarningsInSegment"] == 0 for exp in (early, late))
    for ext in (one, two, alt):
        for chip in ext["comparedToActive"].values():
            assert chip["samples"] == 63 and chip["currentSelfRoundtripMaxPx"] < 5e-9
    assert one["comparedToActive"]["1"]["maxPx"] < 5e-9
    assert 15 < one["comparedToActive"]["2"]["p90Px"] < 16
    assert all(0 < chip["maxPx"] < .04 for chip in two["comparedToActive"].values())
    assert early["coreComparison"]["1"] == dict(embeddedGaiaCoreEqualsPrimary=True,
        embeddedGaiaCoreEqualsHSC30=False, embeddedGaiaCoreEqualsAlternateB=False)
    assert early["coreComparison"]["2"] == dict(embeddedGaiaCoreEqualsPrimary=False,
        embeddedGaiaCoreEqualsHSC30=True, embeddedGaiaCoreEqualsAlternateB=True)
    catalogue = report["catalogue"]
    assert not catalogue["historicalPayloadRecovered"]
    assert all(case["fitColumnsEqualInputRows"] == 4649 for case in catalogue["replay"].values())
    assert catalogue["replay"]["simulatedError"]["requestedEpochs"] == ["2026.696", None]
    assert report["scientificClosures"] == report["nativeExecutions"] == 0


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v147.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v147.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v147.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v147.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", protocol["v147ReportSha256"])
    checked(previous / "protocollo.json", protocol["v147ProtocolSha256"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v148.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V148", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, archivedHeaderletDiscrepanciesVerified=True,
        historicalCatalogueRecovered=False, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV148"] = report_sha
            axis["nextScientificStepV148"] = (
                "Require per-extension WCS identity and distinguish same-name headerlets. "
                "Look for archived references tied to the primary fit, or compare independently verified FLCs.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V148_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v148.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v148.json", "rendiconto-v148.json")}
    files["align_utils.py"] = checked(v146 / "align_utils.py", protocol["alignUtilsSha256"])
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
