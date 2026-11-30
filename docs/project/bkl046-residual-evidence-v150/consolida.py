"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import quantiles
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "b49b53d6fbe22dc1008406d88be4c14eea314790be22f296dc283292d23dd5fb"
previous_knowledge = "a3cf632c5ce9000a0dae80709ad3deb7bb84544585178bfd4bd313b6c9add30a"
previous_ledger = "0aafcfdcd4c5d6ad08bcbacf00ffdfdebbdff29b0f997ec586e70db183979af1"
previous_name = "BKL046-WFC3-LMC-WCS-repliche-v1.zip"
archive_name = "BKL046-WFC3-LMC-2026-trailer-attivi-v1.zip"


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
    assert not report["originalCatalogueRecovered"]
    assert len(report["exposures"]) == 4
    measured, withheld, occurrences = 0, 0, 0
    for name, exposure in report["exposures"].items():
        trailer = exposure["trailer"]
        assert trailer["updateHdu"] == [1, 4] and trailer["processingDate"] == "2026-09-24"
        assert not trailer["completeEpochVisible"] and trailer["fallbackWarnings"] == 0
        assert set(exposure["chips"]) == {"1", "2"}
        for index, chip in exposure["chips"].items():
            assert chip["activeHeaderMatchesTrailer"]
            assert chip["previousEmbeddedMatches"] != trailer["matches"]
            comparable = (name, index) != ("ifk901utq", "1")
            fixed, peak = (chip["diagnostic"]["matches"][mode] for mode in ("fixed7", "peak3"))
            assert fixed["state"] == peak["state"] == ("MEASURED" if comparable else "LOW_COUNTS")
            if not comparable:
                withheld += 1
                assert fixed["holdout"] == 12 and "rows" not in fixed
                continue
            measured += 1
            occurrences += len(fixed["rows"])
            assert [row["sourceId"] for row in fixed["rows"]] == [row["sourceId"] for row in peak["rows"]]
            for row in (fixed, peak):
                p90s = {}
                for key in ("affine2016", "affineObserved"):
                    scores = [point[key] for point in row["rows"]]
                    p90s[key] = quantiles(scores, n=10, method="inclusive")[-1]
                    assert abs(p90s[key] - row["scores"][key]["p90"]) < 1e-12
                assert p90s["affine2016"] < p90s["affineObserved"]
    assert (measured, withheld, occurrences) == (7, 1, 227)


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v149.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v149.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v149.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v149.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", protocol["previousReport"])
    checked(previous / "protocollo.json", protocol["previousProtocol"])
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v150.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V150", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, trailerLinkedSciExtensions=8, measuredSciExtensions=7,
        heldoutOccurrencesPerEstimator=227, candidate2016LowerHoldoutP90=True,
        historicalCatalogueRecovered=False, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV150"] = report_sha
            axis["nextScientificStepV150"] = (
                "Use the evidence linked to the active SCI fit and retain the embedded discrepancy. "
                "Seek exact historical catalogues and validate transfer on a separate field.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V150_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v150.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v150.json", "rendiconto-v150.json")}
    for name in ("riscontro.py", "acquisisci.py", "acquisition.json", "cataloghi.py", "cataloghi.json"):
        files[name] = (root / name).read_bytes()
    for name in protocol["include"]:
        for suffix in ("_trl.fits", "-default.csv", "-observed.csv"):
            filename = name + suffix
            files[filename] = (root / filename).read_bytes()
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
