"""Preserve the complete BKL-046 ledger and reconcile two M8 common-sky diagnostics."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def extent(numbers):
    return [min(numbers), max(numbers)]


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw = {}
    for pin in pins:
        name = pin["name"]
        assert name not in raw and pin["file"] == name + ".json"
        blob = (root / "fonti" / pin["file"]).read_bytes()
        assert (len(blob), digest(blob), sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest()) == (
            pin["bytes"], pin["sha256"], pin["gitBlob"]), name
        raw[name] = blob
    assert raw.keys() == {"knowledge", "ledger", "residual", "lines"}
    knowledge, prior, residual, lines = (json.loads(raw[name]) for name in
                                         ("knowledge", "ledger", "residual", "lines"))
    assert knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V347"
    assert prior["schema"] == "BKL046_RESIDUAL_LEDGER_V347" and prior["knowledgeSha256"] == digest(raw["knowledge"])
    assert prior["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(prior["axes"]) == 25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"]) == 19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert lines["exploratory"] and residual["sourceSha256"] == lines["sourceSha256"]
    assert residual["protocolSha256"] == lines["parentProtocolSha256"]
    for result in (residual, lines):
        assert len(result["pairs"]) == 3
        assert not any(result[key] for key in ("scientificClosures", "nativeExecutions",
                   "absoluteCalibrationAccepted", "exactPsfMatchQualified", "independentUncertaintyCoverage"))
    reports = [[grid for pair in result["pairs"] for grid in pair["grids"]] for result in (residual,lines)]
    assert [g["retainedRows"] for g in reports[0]] == [g["retainedRows"] for g in reports[1]] == [15,16,29,15,2,2]
    selected = [[g for g in report if g["aboveDescriptiveMinimum"]] for report in reports]
    assert len(selected[0]) == len(selected[1]) == 4
    def scope(rows, key):
        return extent([row[key]["metrics"]["medianAbsoluteLineFraction"] for row in rows])
    def local(rows):
        return extent([case["metrics"]["medianAbsoluteLineFraction"] for row in rows
                       for case in row["adjacent"] if case["aboveDescriptiveMinimum"]])
    evidence = dict(
        M8MuseNb659=dict(scope="fixed common-sky blocks, repeated grids with shared support",
            trackedAxes=["FILTER_COLOR/4","DIFFUSE_BACKGROUND/1"],
            productPairCount=3, descriptiveGrids=4, sparseGrids=2,
            linesFractionRaw=scope(selected[0],"raw"),
            linesFractionDemeaned=scope(selected[0],"demeaned"),
            linesFractionAdjacent=local(selected[0]),
            exploratoryHaFractionRaw=scope(selected[1],"raw"),
            exploratoryHaFractionAdjacent=local(selected[1]),
            physicalCauseIdentified=False, scientificClosures=0, nativeExecutions=0),
        outstanding=["Measured PSF, reduction and effective response comparison in the M8 overlaps",
                     "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                     "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V348", baseVersion=347,
                          parentSha256=digest(raw["knowledge"]), incrementV348=evidence, sourcePinsV348=pins)
    data = encode(next_knowledge)
    ledger = dict(prior, schema="BKL046_RESIDUAL_LEDGER_V348", knowledgeSha256=digest(data),
                  previousLedgerSha256=digest(raw["ledger"]), reconciliationV348=dict(
                      allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True, evidence=evidence, sourcePins=pins))
    for key in prior.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        assert prior[key] == ledger[key], key
    output.mkdir()
    (output / "conoscenza-v348.json").write_bytes(data)
    (output / "rendiconto-v348.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))