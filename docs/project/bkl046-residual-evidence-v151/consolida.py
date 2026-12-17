"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "a72a569aebb851936932f8115c65a9f1eddb5f18a323b93071ebbb75768ecbba"
previous_knowledge = "78a7f51e16dae8c7755a1d514ea7d13d4d645fcc87c347a8eb28502cf4e7f186"
previous_ledger = "f90fab5cfd47fb7842eb2e3994648e4f1c8047c9642bbd007ab2dd15a3cf857d"
previous_name = "BKL046-WFC3-LMC-2026-trailer-attivi-v1.zip"
archive_name = "BKL046-IA-unita-provenienza-LMC-v1.zip"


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
    forbidden = ("eligibleIndependentConfirmatoryUnits", "modelCalls", "nativeExecutions", "scientificClosures")
    assert report["historicalData"] and all(report[key] == 0 for key in forbidden)
    assert report["betweenVisitSharedSources"] == 96
    visits = report["visitReports"]
    assert len(visits) == 2
    old, recent = (visits[key] for key in ("GO-11444-2009-07-15", "GO-17905-2026-09-12"))
    assert (old["occurrences"], old["uniqueSources"], old["fixedExposureSplit"]["sharedSources"]) == (992, 440, 206)
    assert (recent["occurrences"], recent["uniqueSources"], recent["fixedExposureSplit"]["sharedSources"]) == (227, 213, 4)
    combined = report["all"]
    assert combined["uniqueSources"] == old["uniqueSources"] + recent["uniqueSources"] - 96 == 557
    assert combined["occurrences"] == old["occurrences"] + recent["occurrences"] == 1219
    cluster, = combined["provenanceComponents"]
    assert set(cluster["visits"]) == set(visits) and len(cluster["exposures"]) == 9
    assert cluster["sources"] == 557 and cluster["occurrences"] == 1219
    bounds = report["illustrativeZeroEvents"]
    assert bounds["asOccurrences"]["zeroEventsUpperRisk"] < .01 < bounds["asDistinctSources"]["zeroEventsUpperRisk"]
    assert bounds["asOccurrences"]["meetsOnePercentAssumingIndependence"]
    assert not bounds["asDistinctSources"]["meetsOnePercentAssumingIndependence"]


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v150.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v150.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v150.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v150.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", protocol["inputs"]["GO-17905-2026-09-12"]["sha"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v151.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V151", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, historicalOccurrences=1219, uniqueSources=557, linkedProvenanceComponents=1,
        eligibleIndependentConfirmatoryUnits=0, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV151"] = report_sha
            axis["nextScientificStepV151"] = (
                "Set the independent unit from causal provenance before assigning tickets or counting outcomes. "
                "Qualify a new blinded sample with documented source and acquisition separation.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V151_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v151.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v151.json", "rendiconto-v151.json")}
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
