"""Reconcile held-out M20 PSF and photometric-zero comparisons to the BKL-046 ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == expected, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in ledger["axes"]}
    owners = {row["id"]: row for row in ledger["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V310"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V310"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    width, scalar, affine = (documents[k] for k in ("width", "scalar", "affine"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (width, scalar, affine))
            and width["m20BaselineReplayed"] and scalar["baselineExactReplay"]
            and affine["baselineExactReplay"] and scalar["trainingOnlyZero"] and affine["trainingOnlyFit"],
            "PSF_TRANSFER_SCOPE")
    require(width["commonStars"] == 30 and width["orionFactor"] == 1.05
            and len(width["externalOnlyPairs"]) == 5
            and all(len(r["pair"]) == 2 for r in width["externalOnlyPairs"]), "EXTERNAL_TRANSFER")
    external = width["externalOnlyPairs"]
    external_stamp_gain = sum(a < b for row in external for a,b in zip(
        row["results"]["orionFactor"]["stampLoss"], row["results"]["logWidth"]["stampLoss"], strict=True))
    external_absolute_gain = sum(row["results"]["orionFactor"]["repeatability"]["medianAbsolute"] <
                                 row["results"]["logWidth"]["repeatability"]["medianAbsolute"] for row in external)
    require((external_stamp_gain, external_absolute_gain) == (8, 2), "EXTERNAL_ENDPOINTS")
    require(set(width["localFolds"]) == set(scalar["folds"]) == set(affine["folds"])
            == {"ra-low", "ra-high", "dec-low", "dec-high"}, "FOLD_ROSTER")
    modes = ("empirical", "logWidth", "orionFactor", "localFactor")
    schemes = ("original", "sharedTrainingZero", "methodTrainingZero")
    scalar_win = {scheme: dict.fromkeys(modes, 0) for scheme in schemes}
    affine_win = dict.fromkeys(modes, 0)
    leverage, cases = 0, 0
    for fold, row in width["localFolds"].items():
        require(row["training"] == row["held"] == 15 and len(row["factors"]) == 10, "HELDOUT_SUPPORT")
        require(len(row["pairs"]) == 5, "PAIR_ROSTER")
        for width_pair, scalar_pair, affine_pair in zip(row["pairs"], scalar["folds"][fold],
                                                        affine["folds"][fold], strict=True):
            require(width_pair["pair"] == scalar_pair["pair"] == affine_pair["pair"], "PAIR_IDENTITY")
            leverage += affine_pair["aboveTrainingLeverage"]
            cases += 1
            for mode in modes:
                ref = scalar_pair["results"]["logWidth"]
                current = scalar_pair["results"][mode]
                air = affine_pair["models"][mode]
                require(current["original"]["medianAbsolute"] ==
                        width_pair["results"][mode]["repeatability"]["medianAbsolute"]
                        and air["constant"]["median"] == current["methodTrainingZero"]["medianAbsolute"]
                        and air["constant"]["p90"] == current["methodTrainingZero"]["p90Absolute"],
                        "REPLAY_ENDPOINTS")
                require(air["trainingRmsAffine"] <= air["trainingRmsConstant"] + 1e-12, "TRAINING_MODEL")
                for scheme in schemes:
                    scalar_win[scheme][mode] += current[scheme]["medianAbsolute"] < ref[scheme]["medianAbsolute"]-1e-12
                affine_win[mode] += air["affine"]["median"] < air["constant"]["median"]-1e-12
    require(cases == scalar["pairFoldCount"] == affine["pairFolds"] == 20
            and leverage == affine["heldStarOccurrencesAboveTrainingLeverage"] == 100
            and affine["heldStarOccurrences"] == 15*cases, "RECONCILE_SCOPE")
    require(all(scalar_win[scheme][mode] == scalar["summary"][scheme][mode]["medianAbsolute"]["improved"]
                for scheme in schemes for mode in modes)
            and all(affine_win[mode] == affine["summary"][mode]["median"]["improved"] for mode in modes),
            "RECONCILE_COMPARISONS")
    dependencies = parent["dependencies"]
    limits = [
        "External seeing-factor transfer uses one independent ZTF field, five time pairs and 30 common stars.",
        "The 20 pair/fold combinations reuse stars and visits; neither fit uses its evaluation stars.",
        "The photometric offset comparison measures repeatability, not absolute flux calibration.",
        "The spatial fit extrapolates beyond parts of the training distribution. Native comparison remains open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V311", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(m20PsfPhotometry=dict(externalWidthFactor=width["orionFactor"],
            externalStampGain=external_stamp_gain, externalMedianGain=external_absolute_gain,
            externalVisits=10, externalPairs=5, matchedStars=30, pairFoldCount=cases,
            scalarVsLogMedianGain=scalar_win, affineVsScalarMedianGain=affine_win,
            aboveTrainingLeverage=leverage, evaluatedOccurrences=cases*15), limits=limits)))
    links = {"PSF_PIXEL/1": ["width", "scalar"], "PSF_PIXEL/3": ["width", "scalar", "affine"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV311" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV311"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V311", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV311=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV311"]
    del reverse["reconciliationV311"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v311.json", knowledge),
                        ("rendiconto-v311.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
