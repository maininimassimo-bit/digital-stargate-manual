"""Preserve the complete BKL-046 ledger and attach the ZTF uncertainty result."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median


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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V302"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V302"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    centering, width, coverage0, m20, offsets, color, headers = (
        documents[k] for k in ("centering", "width", "coverageInitial", "widerM20",
                              "offsets", "colour", "colorHeaders"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (centering, width, coverage0, m20, offsets, color)), "OFFLINE_SCOPE")
    first = centering["pairs"][0]["byMethod"]["gaussian"]
    center_mags = [first[key]["median"] for key in ("fixed", "adjusted")]
    require(centering["baselineReplayed"] and width["baselineReplayed"]
            and width["commonStars"] == 79 and len(width["splits"]) == 2
            and min(center_mags) > .22, "CENTER_WIDTH_SCOPE")
    factors = []
    for folds in width["splits"].values():
        for fold in folds.values():
            train, held = set(fold["trainingIds"]), set(fold["heldIds"])
            require(train.isdisjoint(held) and len(train | held) == 79, "WIDTH_HOLDOUT")
            factors.extend(row["factor"] for row in fold["visitWidths"].values())
    require(len(factors) == 16 and [min(factors), max(factors)] == [.9, 1.1], "VISIT_WIDTHS")
    pairs = m20["pairs"]
    require(coverage0["candidates"] == m20["candidates"] == 31
            and coverage0["visitsVerified"] == 2 and coverage0["completePairs"] == 0
            and m20["visitsVerified"] == 10 and m20["completePairs"] == len(pairs) == 5
            and m20["allFivePairs"] and m20["blankControlReplayed"]
            and len(set.intersection(*(set(pair["measurements"]) for pair in pairs))) == 30
            and all(pair["enoughStarsForComparison"] for pair in pairs), "M20_COHORT")
    gaussian_centered_wins = sum(
        p["byMethod"]["gaussian"]["medianAbsoluteAfterPairShift"] <
        p["byMethod"]["empirical"]["medianAbsoluteAfterPairShift"] for p in pairs)
    require(gaussian_centered_wins == 5, "M20_CENTERED_WINS")
    results = {}
    for field, visits, size in (("M20", 10, 27), ("Orion", 4, 78)):
        require(color["fields"][field]["acceptedColours"] == size
                and color["fields"][field]["exposures"] == visits
                and len(headers[field]) == visits
                and all(o["colour"] == "g-r" for o in headers[field].values()), "COLOR_SCOPE")
        results[field] = {}
        for method in ("empirical", "gaussian"):
            o = [r for folds in offsets["fields"][field].values() for fold in folds
                 for r in fold["results"][method].values()]
            c = [r for folds in color["fields"][field]["comparison"].values() for fold in folds
                 for r in fold["results"][method].values()]
            require(len(o) == len(c) == 4 * visits, "FOLD_COVERAGE")
            require(all(r["local"] < r["raw"] for r in o) if field == "Orion" else
                    all(r["crossField"] < r["raw"] for r in o), "OFFSET_ROSTER_RESULT")
            color_wins = sum(r["publishedColor"]["medianAbsolute"] < r["offsetOnly"]["medianAbsolute"] for r in c)
            if field == "M20":
                require(color_wins == 37, "COLOR_RESULT")
            results[field][method] = dict(
                comparisons=len(c), publishedColorBeatsOffset=color_wins,
                medianPs1Error={key: median(r[key]["medianAbsolute"] for r in c)
                                for key in ("offsetOnly", "publishedColor", "fittedColor")},
                externalOffsetBeatsRaw=sum(r["crossField"] < r["raw"] for r in o),
                localOffsetBeatsRaw=sum(r["local"] < r["raw"] for r in o))
    dependencies = parent["dependencies"]
    limits = [
        "Two fields share the ZTF instrument, CCD configuration and filter.",
        "The held-out partitions reuse sources and visits across comparisons.",
        "Relative PS1-system calibration does not establish absolute ZTF photometry.",
        "Native implementation and final scientific validation require their own evidence.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V303", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(
            orionProfile=dict(firstGaussianPairFixedAndFittedCentre=center_mags,
                              calibratedWidthFactorRange=[min(factors), max(factors)]),
            m20Region=dict(initialCompletePairs=0, finalCompletePairs=5, sharedStars=30,
                           GaussianCenteredWins=gaussian_centered_wins),
            ps1Validation=results, limits=limits)))
    links = {"PSF_PIXEL/2": ["centering", "width"],
             "PSF_PIXEL/3": ["centering", "width", "coverageInitial", "widerM20", "offsets"],
             "FILTER_COLOR/1": ["offsets", "colour", "colorHeaders"],
             "FILTER_COLOR/4": ["widerM20", "colour", "colorHeaders"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV303" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV303"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V303", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV303=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV303"]
    del reverse["reconciliationV303"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v303.json", knowledge),
                        ("rendiconto-v303.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))