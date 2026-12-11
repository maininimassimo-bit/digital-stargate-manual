"""Preserve the evidence on both storage volumes and link the residual ledger."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
base_name = "BKL046-WFC3-LMC-coefficiente-epoca-v1.zip"
archive_name = "BKL046-WFC3-LMC-provenienza-WCS-v1.zip"
previous_archive = "bdad6db3ecf419c33bbdcd0d870dbc19643505081f7abc53ba1b0c4aaef70d71"
previous_knowledge = "51636b84bd93eeff08f285fd5fc862cde84f58e50500e4a51e9a8237137868a8"
previous_ledger = "45a177cb0342dbd7dddb770f10429f1933f06de474f2d8156bb4453d3ae168dc"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(name, value):
    content = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    write_new(root / name, content)
    return digest(content)


def write_new(path, content):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(content)
    assert path.read_bytes() == content


def main():
    for path in (previous / base_name, mirror / base_name):
        assert digest(path.read_bytes()) == previous_archive
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v145.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v145.json")) == previous_ledger
    prior = (previous / "conoscenza-v145.json").read_bytes()
    ledger_raw = (previous / "rendiconto-v145.json").read_bytes()
    assert digest(prior) == previous_knowledge and digest(ledger_raw) == previous_ledger
    base, ledger = json.loads(prior), json.loads(ledger_raw)
    assert len(ledger["axes"]) == 25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    assert digest((previous / "riepilogo.json").read_bytes()) == protocol["diagnosticReference"]
    assert report["commonSources"] == 4649
    assert report["nativeExecutions"] == report["scientificClosures"] == 0
    assert not report["historicalCatalogueRecovered"]
    for product in report["products"].values():
        assert not product["completeEpochParameterVisible"] and product["fallbackWarnings"] == 0
    for result in report["comparisons"].values():
        assert result["rowsWithMotion"] == 3486 and result["rowsWithoutMotion"] == 1163
        assert result["maxShiftWithoutMotionMas"] == 0
        assert result["residualFromLinearMotionMas"]["p90"] < 1.3 < result["shiftMas"]["p90"]
    keys = set(protocol["axes"])
    report_sha = digest(raw)
    knowledge = write_json("conoscenza-v146.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V146", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, currentCatalogueEpochResponseVerified=True,
        historicalCatalogueRecovered=False, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for row in ledger["axes"]:
        if row["id"] in keys:
            row["additionalEvidenceV146"] = report_sha
            row["nextScientificStepV146"] = (
                "Compare an independent reconstruction at each nominal epoch with the archived WCS "
                "and seek exact historical matches before generalizing the transport coefficient.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V146_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge)
    write_json("rendiconto-v146.json", ledger)
    members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
               "conoscenza-v146.json", "rendiconto-v146.json", "acquisisci.py", "servizio.py",
               "acquisition.json", "test-servizio.json", "align.py", "astrometric_utils.py", "runastrodriz.py",
               "iabj02a6q_trl.fits", "ifk901urq_trl.fits",
               "iabj02a6q-observations.json", "ifk901urq-observations.json",
               "catalogo-default.csv", "catalogo-2009.csv", "catalogo-2026.csv")
    files = {name: (root / name).read_bytes() for name in members}
    local, target = root / archive_name, mirror / archive_name
    if not local.exists():
        with ZipFile(local, "x", ZIP_DEFLATED) as archive:
            for name, content in files.items():
                archive.writestr(name, content)
    content = local.read_bytes()
    write_new(target, content)
    for path in (local, target):
        with ZipFile(path) as archive:
            assert archive.namelist() == list(files)
            assert all(archive.read(name) == data for name, data in files.items())
    receipt = dict(reportSha256=report_sha, archiveSha256=digest(content), files=len(files),
                   HReadback=True, KHostedVolumeReadback=True, byteIdenticalReplay=True, scientificClosures=0)
    write_json("custodia.json", receipt)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
