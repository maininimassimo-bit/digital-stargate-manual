"""Verify the held-out comparisons and preserve their custody and ledger links."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median, quantiles
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "ab4c178debc66256bee0d7c0831b7a037565e1fea8f633d216e33f986ea2de7c"
previous_knowledge = "093047a72a3cf018370483c9cbccc55f0e8fc2cf0c1c4a33b4729aa3c3efb13f"
previous_ledger = "1f74102b23b0b182eaf1d9c746fe9d2e91c49c0af21de241d6279ed44c26b409"
previous_name = "BKL046-WFC3-LMC-provenienza-WCS-v1.zip"
archive_name = "BKL046-WFC3-LMC-WCS-epoca-indipendente-v1.zip"


def digest(raw):
    return sha256(raw).hexdigest()


def verified(path, expected):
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
    assert not report["historicalListsRecovered"]
    assert report["scientificClosures"] == report["nativeExecutions"] == 0
    assert set(report["exposures"]) == set(protocol["exposures"])
    cells, unique_ids, occurrences = 0, set(), 0
    for chips in report["exposures"].values():
        assert set(chips) == {"1", "2"}
        for field in chips.values():
            assert sum(field["selection"].values()) == field["inside"]
            peak, fixed = (field["matches"][name] for name in ("peak3", "fixed7"))
            cells += 1
            assert [row["sourceId"] for row in fixed["rows"]] == [row["sourceId"] for row in peak["rows"]]
            occurrences += len(fixed["rows"])
            unique_ids.update(row["sourceId"] for row in fixed["rows"])
            for fitted in (peak, fixed):
                assert fitted["state"] == "MEASURED"
                assert fitted["training"] + fitted["holdout"] == field["selection"]["MEASURED"]
                rows = fitted["rows"]
                assert len({row["sourceId"] for row in rows}) == len(rows) == fitted["holdout"]
                assert all(sha256(row["sourceId"].encode()).digest()[0] % 2 for row in rows)
                for key, score in fitted["scores"].items():
                    errors = [row[key] for row in rows]
                    assert abs(quantiles(errors, n=10, method="inclusive")[-1] - score["p90"]) < 1e-12
                    assert abs(median(errors) - score["median"]) < 1e-12
                    assert sum(error > protocol["settings"]["quarterPixel"] for error in errors) == score["aboveQuarter"]
                scores = fitted["scores"]
                assert scores["raw2016"]["p90"] < scores["rawObserved"]["p90"]
                assert scores["affine2016"]["p90"] < scores["affineObserved"]["p90"]
                assert fitted["pairedBetterWithObserved"] == sum(row["affineObserved"] < row["affine2016"] for row in rows)
    assert cells == 4 and occurrences == 458
    return cells, occurrences, len(unique_ids)


def main():
    for path in (previous / previous_name, mirror / previous_name):
        verified(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v146.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v146.json")) == previous_ledger
    base = json.loads(verified(previous / "conoscenza-v146.json", previous_knowledge))
    ledger = json.loads(verified(previous / "rendiconto-v146.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    verified(previous / "riepilogo.json", protocol["previousReport"])
    verified(previous / "protocollo.json", protocol["previousProtocol"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    cells, occurrences, ids = check_report(report, protocol)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v147.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V147", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, exposureChipPairs=cells,
        heldOutOccurrencesPerEstimator=occurrences, uniqueHeldOutIDs=ids,
        candidate2016LowerHoldoutP90=True, historicalCatalogueRecovered=False,
        operationalAdmissionsChanged=False, scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV147"] = report_sha
            axis["nextScientificStepV147"] = (
                "Trace the historical Gaia column mapping and any subsequent WCS replacement. "
                "Repeat on independently qualified FLCs or a recovered pipeline reference list.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V147_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v147.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v147.json", "rendiconto-v147.json")}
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
                   uniqueHeldOutIDs=ids, byteIdenticalReplay=True, HReadback=True,
                   KHostedVolumeReadback=True, scientificClosures=0)
    put("custodia.json", receipt)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
