"""Check the WCS provenance findings and link the immutable addendum."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
previous_archive = "c7f3f899a5941d15fa6758107bcf599897c7a6169f33a4d8e3ffc5e6dcda0acc"
previous_knowledge = "0eae9c445925cb760e5732446acd0992677a5afbb5a4cd04f9a9c8f7515e51ec"
previous_ledger = "d57c584f5f689b8e26d688e646d1528432684575ed584cae3fff1baa481f03e1"
previous_name = "BKL046-consegna-pubblica-replay-v1.zip"
archive_name = "BKL046-IC1805-maschera-ausiliaria-v1.zip"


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
    assert report["independentPhysicalFields"] == 1 and report["signalInjectedOnAlignedGrid"]
    assert len(report["trials"]) == 504 and len(report["summary"]) == 7
    combos, science, by_profile = set(), set(), {}
    plane_loss = []
    for trial in report["trials"]:
        assert trial["state"] == "EVALUABLE"
        pair = tuple(trial["science"])
        a, b = map(tuple, trial["auxiliary"])
        assert len(set(pair + a + b)) == 6
        assert len(a) == len(b) == len(pair) == 2
        combos.add((a, b))
        science.add(pair)
        by_profile[trial["profile"]] = by_profile.get(trial["profile"], 0) + 1
        assert trial["beforeKept"] == trial["afterKept"] == 192
        assert trial["changedCells"] == trial["cleanAfterExcluded"] == 0
        assert trial["contaminated"] == trial["contaminatedAfterKept"] > 0
        for name, modes in trial["models"].items():
            assert modes["dynamic"] == modes["fixedAfter"]
            metrics = modes["dynamic"]
            assert not metrics["passed"] and max(abs(metrics["relativeFluxError"]), metrics["relativeL2"]) > .05
            if name == "plane":
                plane_loss.append(-metrics["relativeFluxError"])
    assert len(science) == 72 and len(combos) == 9
    assert all(v == 72 for v in by_profile.values())
    assert len(plane_loss) == 504 and .32 < min(plane_loss) < .34 and .67 < max(plane_loss) < .69


def main():
    for path in (previous / previous_name, mirror / previous_name):
        checked(path, previous_archive)
        with ZipFile(path) as archive:
            assert digest(archive.read("conoscenza-v152.json")) == previous_knowledge
            assert digest(archive.read("rendiconto-v152.json")) == previous_ledger
    base = json.loads(checked(previous / "conoscenza-v152.json", previous_knowledge))
    ledger = json.loads(checked(previous / "rendiconto-v152.json", previous_ledger))
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    checked(previous / "riepilogo.json", "6e6b5bf78d463dbb34025f59efde9209f3a149840ed2d2d9ee09cd38c7b489cc")
    assert json.loads((root / "controllo.json").read_bytes())["matchingResidualExcluded"] == 9
    raw = (root / "riepilogo.json").read_bytes()
    assert raw == (root / "replay" / "riepilogo.json").read_bytes()
    report = json.loads(raw)
    assert digest(protocol_raw) == report["protocolSha256"]
    check_report(report)
    report_sha = digest(raw)
    keys = set(protocol["axes"])
    knowledge_sha = put("conoscenza-v153.json", dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V153", baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"], parentSha256=previous_knowledge,
        axes=sorted(keys), reportSha256=report_sha, auxiliaryPairsDisjointWithinEachTest=True, trials=504, jointFluxShapePasses=0,
        independentPhysicalFields=1, operationalAdmissionsChanged=False,
        scientificClosures=0, finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in keys:
            axis["additionalEvidenceV153"] = report_sha
            axis["nextScientificStepV153"] = (
                "Check detectability and support separately. The auxiliary residual mask failed at the fixed 2 ADU contrast. "
                "Seek an external tracer with adequate sensitivity and quantify transfer uncertainty before a native experiment.")
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V153_ADDENDUM", previousLedgerSha256=previous_ledger,
                  knowledgeSha256=knowledge_sha)
    put("rendiconto-v153.json", ledger)
    files = {name: (root / name).read_bytes() for name in (
        "README.md", "protocollo.json", "misura.py", "riepilogo.json",
        "consolida.py", "conoscenza-v153.json", "rendiconto-v153.json", "controllo.py", "controllo.json")}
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
