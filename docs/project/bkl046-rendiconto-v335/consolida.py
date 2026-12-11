"""Append ASI, QHY preparation and v571 content evidence to the BKL-046 ledger."""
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
    require(set(pins) == {"knowledge", "ledger", "residual", "flat", "tile", "dose", "fits"}, "PIN_SET")
    data = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(len(raw) == pin["byteLength"] and digest(raw) == pin["sha256"], f"SOURCE_{key}")
        data[key] = json.loads(raw)
    knowledge, ledger = data["knowledge"], data["ledger"]
    coverage = dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V334" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V334" and
            ledger["knowledgeSha256"] == pins["knowledge"]["sha256"] and ledger["coverage"] == coverage and
            len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19 and
            all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"], "PARENT")

    flat, tile, dose, fits, residual = (data[key] for key in ("flat", "tile", "dose", "fits", "residual"))
    require(flat["scientificClosures"] == tile["scientificClosures"] == dose["scientificClosures"] ==
            fits["scientificClosures"] == 0 and
            flat["nativeExecutions"] == tile["nativeExecutions"] == fits["nativeExecutions"] == 0,
            "EVIDENCE_SCOPE")
    require(flat["wholePairs"] == tile["wholePairs"] == 7 and flat["lightLevels"] == 1 and
            flat["historicalDarkCasesReplayedExactly"] == 2520 and
            tile["previousFlatReportReplayedExactly"] and flat["flatCases"] == tile["detailedCases"] == 1260 and
            not flat["doseLinearityQualified"] and not tile["calibratedCoverageAccepted"], "ASI_SCOPE")
    half_flat = flat["summary"]["3"]
    half_tile = tile["summary"]["3"]
    fixed = half_flat["sameFlat"]["sharedWeights"]
    inherited = half_flat["matchedDark"]["sharedWeights"]
    require(abs(half_tile["zero"]["exceedanceFraction"] - fixed["exceedanceFraction"]) < 1e-12 and
            all(after < before for before, after in zip(half_tile["zero"]["wholePairFractions"],
                 half_tile["medianOtherTiles"]["wholePairFractions"], strict=True)), "ASI_PAIR_EFFECTS")
    require(dose["synthetic"] and not dose["actualCameraConnected"] and dose["unmonitoredRefused"] and
            dose["duplicateExposureRefused"] and fits["synthetic"]["syntheticFITS"] == 192 and
            fits["synthetic"]["flatDarkPairs"] == 48 and fits["synthetic"]["heldDoseFolds"] == 42 and
            fits["synthetic"]["monitorWindowMismatchRefused"] and fits["synthetic"]["modifiedFitsRefused"] and
            fits["archivalControl"]["exactFrames"] == 4 and
            not fits["archivalControl"]["independentMonitorPresent"], "QHY_FIXTURE_SCOPE")
    require(residual["residualUniqueContent"] == 14 and residual["residualOccurrences"] == 15 and
            not residual["contentRightsApproved"] and not residual["fullRemoteRecoveryVerified"] and
            not residual["fileUploadPerformed"] and not residual["publisherInvoked"], "V571_SCOPE")
    additions = dict(sources={key: pins[key] for key in ("residual", "flat", "tile", "dose", "fits")},
                     asi2600mc=dict(wholePairs=7, illuminationLevels=1,
                        halfPixelSameFlatVarianceRatio=fixed["medianVarianceRatio"],
                        halfPixelExceedance=dict(zero=fixed["exceedanceFraction"],
                            matchedDark=inherited["exceedanceFraction"],
                            samePairOtherTiles=half_tile["medianOtherTiles"]["exceedanceFraction"],
                            otherPairsSameTile=half_tile["sameTileOtherPairs"]["exceedanceFraction"]),
                        relatedAxes=["NOISE_FLUX/1", "NOISE_FLUX/2", "NOISE_FLUX/3"]),
                     qhy695a=dict(acquisitionProtocolTestedOffline=True, syntheticFits=192,
                                  archivedAsiFitsRead=4, hardwareTested=False, independentDoseAcquired=False),
                     v571=dict(originalCapsuleSha256=residual["exactCapsuleSha256"], residualOccurrences=15,
                               residualUniqueContent=14, completeRemoteRecoveryVerified=False))
    next_knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V335", baseVersion=knowledge["baseVersion"],
                                 parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"],
                                 dependencies=knowledge["dependencies"], scientificClosures=0,
                                 finalKnowledgeAccepted=False, additions=additions))
    next_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V335", previousLedgerSha256=pins["ledger"]["sha256"],
                       knowledgeSha256=digest(next_knowledge), scientificClosuresAdded=0,
                       reconciliationV335=dict(evidence=additions, allScientificAxesPreserved=True,
                                               allOwnerCriteriaPreserved=True))
    require(all(next_ledger[key] == ledger[key] for key in ("axes", "ownerCriteria", "coverage")), "LEDGER_SCOPE")
    raw_ledger = encode(next_ledger)
    output.mkdir()
    for name, raw in (("conoscenza-v335.json", next_knowledge), ("rendiconto-v335.json", raw_ledger)):
        with (output / name).open("xb") as target:
            target.write(raw)
    print(json.dumps(dict(knowledgeSha256=digest(next_knowledge), ledgerSha256=digest(raw_ledger), coverage=coverage)))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))