"""Append M20 width, blend and astrometry evidence to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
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
    require(set(pins) == {"knowledge", "ledger", "blend", "isolated", "astrometry"}, "PIN_SET")
    data = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(len(raw) == pin["byteLength"] and digest(raw) == pin["sha256"], f"SOURCE_{key}")
        data[key] = json.loads(raw)
    knowledge, ledger = data["knowledge"], data["ledger"]
    coverage = dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V335" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V335" and
            ledger["knowledgeSha256"] == pins["knowledge"]["sha256"] and ledger["coverage"] == coverage and
            len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19 and
            all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"], "PARENT")

    blended, isolated, astro = (data[key] for key in ("blend", "isolated", "astrometry"))
    require(all(row["scientificClosures"] == row["nativeExecutions"] == 0
                and row["historicalReplayExact"] for row in (blended, isolated, astro)), "EVIDENCE_SCOPE")
    require(blended["matchedBaselineAggregates"] == 360 and blended["detailedCases"] == 1800 and
            [blended["separations"][str(sep)]["unsupported"] for sep in (2, 4, 6)] == [90, 102, 102] and
            not blended["physicalPsfWidthQualified"], "BLEND_SCOPE")
    folds = isolated["folds"]
    loss = [case for fold in folds for case in fold["stampLoss"].values()]
    mags = [case["models"] for fold in folds for case in fold["photometry"]]
    require(isolated["allModelCommonStars"] == 27 and isolated["originalCommonStars"] == 30 and
            len(loss) == 40 and len(mags) == 20 and not isolated["crowdedFieldCalibrationQualified"],
            "ISOLATED_SCOPE")
    loss_better = sum(row["trained"] < row["original"] for row in loss)
    repeat_better = sum(row["trained"]["medianAbsoluteDifference"] < row["original"]["medianAbsoluteDifference"]
                        for row in mags)
    require((loss_better, repeat_better) == (35, 2), "ISOLATED_REPLAY")
    require(not astro["crowdedFieldAstrometryQualified"] and astro["visits"] == 10 and
            astro["originalCommonStars"] == 30 and len(astro["folds"]) == 4, "ASTROMETRY_SCOPE")
    evaluated = [row for fold in astro["folds"] for row in fold["visits"] if row["status"] == "EVALUATED"]
    require(evaluated, "HELD_ASTROMETRY_SUPPORT")
    half_raw = sum(row["atLeastHalfPixelRaw"] for row in evaluated)
    half_corrected = sum(row["atLeastHalfPixelCorrected"] for row in evaluated)
    held = sum(row["held"] for row in evaluated)
    additions = dict(sources={key: pins[key] for key in ("blend", "isolated", "astrometry")},
                     m20Blend=dict(scopedModelComparisons=blended["detailedCases"],
                                   separationCounts=blended["separations"], relatedAxes=["SATURATION_BLEND/2"]),
                     m20Isolated=dict(commonStars=27, stampLossImproved=loss_better,
                                      stampLossComparisons=len(loss), photometricRepeatabilityImproved=repeat_better,
                                      photometricComparisons=len(mags), relatedAxes=["PSF_PIXEL/4", "FILTER_COLOR/3"]),
                     m20Astrometry=dict(heldComparisons=held, atLeastHalfPixelRaw=half_raw,
                                       atLeastHalfPixelCorrected=half_corrected,
                                       fitsShareArchivedStars=True, crowdedCalibrationQualified=False))
    next_knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V336", baseVersion=knowledge["baseVersion"],
                                 parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"],
                                 dependencies=knowledge["dependencies"], scientificClosures=0,
                                 finalKnowledgeAccepted=False, additions=additions))
    next_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V336", previousLedgerSha256=pins["ledger"]["sha256"],
                       knowledgeSha256=digest(next_knowledge), scientificClosuresAdded=0,
                       reconciliationV336=dict(evidence=additions, allScientificAxesPreserved=True,
                                               allOwnerCriteriaPreserved=True))
    require(all(next_ledger[key] == ledger[key] for key in ("axes", "ownerCriteria", "coverage")), "LEDGER_SCOPE")
    raw_ledger = encode(next_ledger)
    output.mkdir()
    for name, raw in (("conoscenza-v336.json", next_knowledge), ("rendiconto-v336.json", raw_ledger)):
        with (output / name).open("xb") as target:
            target.write(raw)
    print(json.dumps(dict(knowledgeSha256=digest(next_knowledge), ledgerSha256=digest(raw_ledger), coverage=coverage)))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))