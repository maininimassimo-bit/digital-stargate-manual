"""Preserve the complete BKL-046 ledger and attach the ZTF uncertainty result."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V299"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V299"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    ztf = documents["ztfPairHoldout"]
    require(ztf["schema"] == "BKL046_M20_WCS_BLANK_SCALE_HELD_OUT_PAIR_V1"
            and ztf["commonPositions"] == 332 and ztf["distinctNights"] == 10
            and ztf["scientificClosures"] == ztf["nativeExecutions"] == 0, "NOISE_SCOPE")
    by_grid = {}
    for grid in ("brightGrid", "darkGrid"):
        routes = ztf["routes"][grid]
        full = routes["inverseInputVariance"]["fullSigma"]
        diagonal = routes["inverseInputVariance"]["diagonalSigma"]
        equal = routes["equal"]["fullSigma"]
        require(full["improved"] == 4 and diagonal["improved"] == 5
                and len(full["folds"]) == len(diagonal["folds"]) == 5
                and equal["medianErrorBefore"] < equal["medianErrorAfter"], "NOISE_COUNTS")
        by_grid[grid] = {
            weight: {model: {key: value for key, value in summary.items() if key != "folds"}
                     for model, summary in comparisons.items()}
            for weight, comparisons in routes.items()
        }
    dependencies = parent["dependencies"]
    limits = [
        "One field and one point-source flux estimator across the five pairs.",
        "Weighting methods and reference grids reuse the same exposures.",
        "Aggregate blank-scale agreement leaves per-position covariance and native propagation open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V300", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(ztfPairHoldout=dict(commonPositions=332, distinctNights=10,
                                         metricsByGrid=by_grid, limits=limits))))
    axis = axes["NOISE_FLUX/3"]
    require("additionalEvidenceV300" not in axis, "IMMUTABLE_LINK")
    axis["additionalEvidenceV300"] = dict(references=["ztfPairHoldout"], statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V300", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV300=dict(sources=sources, criteriaSupplemented=["NOISE_FLUX/3"],
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    del next(row for row in reverse["axes"] if row["id"] == axis["id"])["additionalEvidenceV300"]
    del reverse["reconciliationV300"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v300.json", knowledge),
                        ("rendiconto-v300.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))