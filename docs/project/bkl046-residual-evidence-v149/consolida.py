"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import quantiles
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "96c0f987287a8cf1722c7d782ff807052ba841960aecff2361376d5f77ff3491"
previous_knowledge = "e44dd5eee9df7e6c192c56656e1473027bf7a304b2eec15df993951dcbbe2533"
previous_ledger = "9d4dbce24a00e41dcff4ec609be1b37e487d6e63ada42081412593122d1536f5"
previous_name = "BKL046-WFC3-LMC-WCS-headerlet-v1.zip"
archive_name = "BKL046-WFC3-LMC-WCS-repliche-v1.zip"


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
    exposures = report["exposures"]
    assert len(exposures) == 9
    qualified, withheld, occurrences = [], [], 0
    for name, chips in exposures.items():
        assert set(chips) == {"1", "2"}
        for version, item in chips.items():
            one, = item["checked"]
            measured = item["state"] == "QUALIFIED"
            expected = name.startswith("iab") and version == "1"
            assert measured == expected
            if not measured:
                assert "diagnostic" not in item
                withheld.append(one)
                if name.startswith("iab"):
                    assert 15.6 < one["maxPx"] < 15.8
                    assert one["embeddedMatches"] == one["activeMatches"]
                else:
                    assert one["embeddedMatches"] != one["activeMatches"]
                    assert .01 < one["maxPx"] < .055
                continue
            assert one["maxPx"] < 1e-8 and one["embeddedMatches"] == one["activeMatches"]
            fixed, peak = (item["diagnostic"]["matches"][name] for name in ("fixed7", "peak3"))
            assert fixed["state"] == peak["state"] == "MEASURED"
            assert [r["sourceId"] for r in fixed["rows"]] == [r["sourceId"] for r in peak["rows"]]
            occurrences += len(fixed["rows"])
            qualified.append(fixed)
            for row in (fixed, peak):
                quantile = lambda key: quantiles([point[key] for point in row["rows"]],
                                                n=10, method="inclusive")[-1]
                p2016, pepoch = (row["scores"][key]["p90"] for key in ("affine2016", "affineObserved"))
                assert abs(quantile("affine2016") - p2016) < 1e-12
                assert abs(quantile("affineObserved") - pepoch) < 1e-12
                assert p2016 < pepoch
    assert len(qualified) == 5 and len(withheld) == 13 and occurrences == 992


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v148.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v148.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v148.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v148.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", protocol["v148"]["report"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v149.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V149", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, qualifiedSciExtensions=5, withheldSciExtensions=13,
        heldoutOccurrencesPerEstimator=992, candidate2016LowerHoldoutP90=True,
        historicalCatalogueRecovered=False, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV149"] = report_sha
            axis["nextScientificStepV149"] = (
                "Find an independent visit with primary and embedded WCS agreement on both SCI extensions. "
                "Identify separately any contemporary trailer or catalog evidence for the active solutions.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V149_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v149.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v149.json", "rendiconto-v149.json")}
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
