"""Reconcile the independent M20 spatial split sensitivity into the open ledger."""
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


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False,
                       ensure_ascii=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, pin) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == pin, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    interleaved = documents["study"]
    blocked = documents["blocked"]
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V311"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V311"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")
    require(interleaved["schema"] == "BKL046_ZTF_M20_INTERLEAVED_AFFINE_ZERO_TRANSFER_V1"
            and interleaved["baselineExactReplay"] and interleaved["trainingOnlyFit"]
            and interleaved["nativeExecutions"] == interleaved["scientificClosures"] == 0
            and interleaved["blockedSummary"] == blocked["summary"], "STUDY_SCOPE")
    folds = interleaved["interleavedFolds"]
    require(set(folds) == {"ra-0", "ra-1", "dec-0", "dec-1"}, "FOLD_ROSTER")
    pairs = sorted(tuple(row["pair"]) for row in blocked["folds"]["ra-low"])
    rows = []
    leverage = 0
    for fold in folds.values():
        require(fold["training"] == fold["held"] == 15
                and sorted(tuple(row["pair"]) for row in fold["pairs"]) == pairs,
                "FOLD_SUPPORT")
        leverage += fold["heldStarsAboveTrainingLeverage"] * len(fold["pairs"])
        rows.extend(fold["pairs"])
    require(len(rows) == interleaved["pairFolds"] == blocked["pairFolds"] == 20
            and len(rows) * 15 == interleaved["heldOccurrences"] == 300
            and leverage == interleaved["interleavedAboveTrainingLeverage"] == 40
            and interleaved["blockedAboveTrainingLeverage"]
            == blocked["heldStarOccurrencesAboveTrainingLeverage"] == 100, "LEVERAGE")
    comparison = {}
    for model in ("empirical", "logWidth", "orionFactor", "localFactor"):
        comparison[model] = {}
        for metric in ("median", "p90"):
            differences = [row["results"][model]["affine"][metric] -
                           row["results"][model]["scalar"][metric] for row in rows]
            scores = dict(improved=sum(value < -1e-12 for value in differences),
                          worsened=sum(value > 1e-12 for value in differences))
            require(scores == interleaved["interleavedSummary"][model][metric]
                    and scores["improved"] <= len(rows) // 2, "ENDPOINTS")
            comparison[model][metric] = dict(blocked=blocked["summary"][model][metric]["improved"],
                                             interleaved=scores["improved"])
    limits = [
        "Both split strategies reuse the same 30 stars and ten visits.",
        "Interleaving changes sample membership and leverage together.",
        "Repeatability is evaluated on held-out stars. Absolute calibration, additional fields and native transfer remain open.",
    ]
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V312",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(m20SpatialSplit=dict(comparison=comparison,
                                pairFolds=len(rows), evaluatedOccurrences=len(rows)*15,
                                leverageAboveTraining=dict(blocked=100, interleaved=leverage)),
                                limits=limits)))
    ledger = deepcopy(previous)
    scoped_axes = [axis for axis in ledger["axes"] if axis["id"] == "PSF_PIXEL/3"]
    require(len(scoped_axes) == 1 and scoped_axes[0]["open"]
            and "additionalEvidenceV312" not in scoped_axes[0], "LEDGER_SCOPE")
    scoped_axes[0]["additionalEvidenceV312"] = dict(references=["blocked", "study"], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V312", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV312=dict(sources=sources, criteriaSupplemented=["PSF_PIXEL/3"],
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] == "PSF_PIXEL/3":
            del axis["additionalEvidenceV312"]
    del reverse["reconciliationV312"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v312.json", knowledge), ("rendiconto-v312.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
