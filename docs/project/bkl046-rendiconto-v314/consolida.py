"""Reconcile the independent Orion repeatability and PS1 results into BKL-046."""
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


def treatment(study, references, group, expected):
    result = {}
    for split in ("blocked", "interleaved"):
        folds = study["strategies"][split]["folds"]
        require(len(folds) == 4, "FOLD_ROSTER")
        rows = [row for fold in folds.values() for row in (fold[group] if group else fold)]
        require(len(rows) == expected, "SAMPLE_SCOPE")
        result[split] = {}
        for mode in ("empirical", "gaussian"):
            summary = {}
            for ref in references:
                scores = {}
                for metric in ("median", "p90"):
                    differences = sorted(row["results"][mode]["affine"][metric] -
                                         row["results"][mode][ref][metric] for row in rows)
                    midpoint = len(differences) // 2
                    result_row = dict(improved=sum(value < -1e-12 for value in differences),
                                      worsened=sum(value > 1e-12 for value in differences),
                                      medianDelta=(differences[midpoint-1] + differences[midpoint]) / 2)
                    declared = study["strategies"][split]["summaries"][mode]
                    require(result_row == (declared if group else declared[ref])[metric],
                            "ENDPOINT_RECONCILIATION")
                    scores[metric] = result_row
                summary[ref] = scores
            result[split][mode] = summary
    return result


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, pin) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == pin, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    repeats = documents["orion"]
    ps1 = documents["ps1"]
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V313"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V313"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")
    require(repeats["schema"] == "BKL046_ZTF_ORION_HELDOUT_ZERO_TRANSFER_V1"
            and ps1["schema"] == "BKL046_ZTF_ORION_PS1_HELDOUT_AFFINE_V1"
            and all(study["commonStars"] == 79 and study["trainingOnlyFit"]
                    and study["nativeExecutions"] == study["scientificClosures"] == 0
                    for study in (repeats, ps1))
            and ps1["scalarEndpointsReplayed"] == 32
            and all(ps1["sourcePins"][key] == pin for key, pin in repeats["sourcePins"].items()),
            "STUDY_SCOPE")
    repeatability = treatment(repeats, ("scalar",), "pairs", 8)
    agreement = treatment(ps1, ("scalarMedian", "scalarMean"), None, 16)
    leverage = {key: value["aboveTrainingLeverage"] for key, value in repeats["strategies"].items()}
    require(leverage == dict(blocked=296, interleaved=6)
            and all(value["evaluatedOccurrences"] == 316 for value in repeats["strategies"].values()),
            "LEVERAGE")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V314",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(orionPhotometricZero=dict(commonStars=79, visits=4,
                                nativeComparisonPending=True, withinFieldRepeatability=repeatability,
                                heldOutPs1Agreement=agreement, leverageAboveTraining=leverage),
                                limits=[
                                    "Orion is a separate field from M20; its folds still reuse the same four visits and stars.",
                                    "PS1 agreement and relative between-visit repeatability assess different endpoints.",
                                    "The scalar median remains the comparator until a separate reviewed comparison supports a method change.",
                                ])))
    ledger = deepcopy(previous)
    scoped_axes = [axis for axis in ledger["axes"] if axis["id"] == "PSF_PIXEL/3"]
    require(len(scoped_axes) == 1 and scoped_axes[0]["open"]
            and "additionalEvidenceV314" not in scoped_axes[0], "LEDGER_SCOPE")
    scoped_axes[0]["additionalEvidenceV314"] = dict(references=["orion", "ps1"], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V314", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV314=dict(sources=sources, criteriaSupplemented=["PSF_PIXEL/3"],
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] == "PSF_PIXEL/3":
            del axis["additionalEvidenceV314"]
    del reverse["reconciliationV314"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v314.json", knowledge), ("rendiconto-v314.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
