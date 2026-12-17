"""Append M8 overlap and 30 Doradus continuum evidence to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main(root, output):
    pins = json.loads((root / "fonti.json").read_text(encoding="utf-8-sig"))
    require(set(pins) == {"knowledge", "ledger", "sky", "transfer", "annulus"}, "PIN_SET")
    data = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(len(raw) == pin["byteLength"] and digest(raw) == pin["sha256"], f"SOURCE_{key}")
        data[key] = json.loads(raw)
    knowledge, ledger = data["knowledge"], data["ledger"]
    coverage = dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V333" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V333" and
            ledger["knowledgeSha256"] == pins["knowledge"]["sha256"] and ledger["coverage"] == coverage and
            len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19 and
            all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"], "PARENT")

    sky, transfer, annulus = (data[key] for key in ("sky", "transfer", "annulus"))
    require(all(row["nativeExecutions"] == row["scientificClosures"] == 0 for row in (sky, transfer, annulus)) and
            not sky["absoluteCalibrationAccepted"] and not transfer["absoluteCalibrationAccepted"] and
            not annulus["calibratedFluxAccepted"], "SCIENCE_SCOPE")
    require(transfer["overlapSha256"] == pins["sky"]["sha256"] and
            len(sky["pairs"]) == len(transfer["pairs"]) == 3 and not sky["vphasObservationUsedAsReference"],
            "OVERLAP_SCOPE")
    pairs = []
    for source, check in zip(sky["pairs"], transfer["pairs"], strict=True):
        require((source["left"], source["right"]) == (check["left"], check["right"]), "PAIR_MISMATCH")
        folds = [fold for grid in check["grids"] for fold in grid["folds"]]
        evaluated = [fold["metrics"]["NB659MeasuredBand"] for fold in folds if fold["status"] == "EVALUATED"]
        fitted = [fold for fold in evaluated if fold["positiveGain"]["status"] == "EVALUATED"]
        pairs.append(dict(left=source["left"], right=source["right"], eligibleFolds=len(evaluated),
                          plannedFolds=len(folds), bandGainFolds=len(fitted),
                          bandGainImproved=sum(fold["positiveGain"]["nrmse"] < fold["identity"]["nrmse"] for fold in fitted),
                          bandMedianSymmetricDifference=[grid["summaries"]["NB659MeasuredBand"]["medianSymmetricDifference"]
                                                         for grid in source["grids"]]))
    require([row["eligibleFolds"] for row in pairs] == [4, 4, 0] and
            [row["bandGainImproved"] for row in pairs] == [0, 4, 0], "TRANSFER_REPLAY")
    require(annulus["baselineReplayExact"] and len(annulus["rows"]) == 32 and
            all(row["status"] == "EVALUATED" for row in annulus["rows"]), "ANNULUS_FOLDS")
    medians = {mode: median(abs(row["models"]["N673.t060"]["estimates"][mode]["apertureErrorDn"])
                           for row in annulus["rows"])
               for mode in ("fixed", "offset", "offsetAndR")}
    require(abs(medians["fixed"] - medians["offset"]) < 1e-8 and medians["offsetAndR"] > medians["fixed"],
            "ANNULUS_RESULT")

    additions = dict(sources={key: pins[key] for key in ("sky", "transfer", "annulus")},
                     m8SkyOverlap=dict(pairs=pairs, relatedAxes=["FILTER_COLOR/4"], calibratedDiffuseFlux=False),
                     doradusHeldAnnulus=dict(folds=32, apertureCount=2, shortN673MedianApertureErrorDn=medians,
                                           relatedAxes=["DIFFUSE_BACKGROUND/3"], calibratedDiffuseFlux=False))
    next_knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V334", baseVersion=knowledge["baseVersion"],
                                 parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"],
                                 dependencies=knowledge["dependencies"], scientificClosures=0,
                                 finalKnowledgeAccepted=False, additions=additions))
    next_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V334", previousLedgerSha256=pins["ledger"]["sha256"],
                       knowledgeSha256=digest(next_knowledge), scientificClosuresAdded=0,
                       reconciliationV334=dict(evidence=additions, allScientificAxesPreserved=True,
                                               allOwnerCriteriaPreserved=True))
    require(all(next_ledger[key] == ledger[key] for key in ("axes", "ownerCriteria", "coverage")), "LEDGER_SCOPE")
    raw_ledger = encode(next_ledger)
    output.mkdir()
    for name, raw in (("conoscenza-v334.json", next_knowledge), ("rendiconto-v334.json", raw_ledger)):
        with (output / name).open("xb") as target:
            target.write(raw)
    print(json.dumps(dict(knowledgeSha256=digest(next_knowledge), ledgerSha256=digest(raw_ledger), coverage=coverage)))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))