"""Reconcile measured WFC3 dither sensitivities to the BKL-046 ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V305"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V305"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    single, cross, support, stress, centroids = (documents[k] for k in (
        "wfcSingle", "wfcCrossVisit", "lmcSupport", "lmcStress", "lmcCentroids"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (single, cross, support, stress, centroids)), "OFFLINE_SCOPE")
    require(single["astrometryReplayed"] and single["nominalWeightsReplayed"]
            and not single["fullFourExposureErrorsMeasured"] and len(single["rejectedPairs"]) == 4
            and cross["crossVisitReference"] and not cross["independentDitherBank"],
            "47TUC_SCOPE")
    cross_cases = [next(c for c in r["cases"] if c["method"] == "fixed7" and
                        c["correction"] == "translation") for r in cross["results"]]
    require([(r["allAcceptedCommon"], r["heldOut"], len(r["used"])) for r in cross_cases]
            == [(13, 167, 2), (144, 144, 2)], "47TUC_COMMON_SUPPORT")
    uv1, uv2 = (r["cases"] for r in support["results"])
    require(len(uv1) == len(uv2) == 6 and all(a["frames"] == b["frames"]
            for a, b in zip(uv1, uv2, strict=True))
            and all(c["sameChipInBounds"] == 0 for c in uv1+uv2), "LMC_ROSTER")
    common = [r["sharedSupport"]["positions"] for r in (uv1[-1], uv2[-1])]
    totals = [a["sharedSupport"]["weightedPass"] + b["sharedSupport"]["weightedPass"]
              for a, b in zip(uv1, uv2, strict=True)]
    require(common == [72, 73] and totals == [64, 69, 68, 67, 70, 112]
            and totals[:-1] == stress["weightedPassSameQuartet"]
            and stress["weightedPassSeparateQuartetPerChip"] == 73, "LMC_WEIGHTED_COUNTS")
    require(stress["previousAstrometryReplayed"] and stress["previousGeometryReplayed"]
            and not stress["jointTranslationMeasured"] and len(stress["cases"]) == 8,
            "LMC_REPLAY")
    margins = []
    for row in stress["cases"]:
        five, = [c for c in row["cases"] if len(c["frames"]) == 5]
        quartets = [c for c in row["cases"] if len(c["frames"]) == 4]
        require(len(quartets) == 3 and row["points"] == common[row["referencePlane"]-1], "LMC_QUANTILES")
        margins.append(five["p10MedianP90"][0] - max(c["p10MedianP90"][2] for c in quartets))
    require(min(margins) > 0, "LMC_STRESS_MARGIN")
    catalog = []
    for cell in centroids["comparisons"]:
        if cell["state"] != "EVALUATED" or cell["trainingCheck"]["outcome"] != "PASS":
            continue
        key = (cell["reference"], cell["anchorChip"], cell["exposure"], cell["chip"])
        stars = {r["sourceId"] for r in cell["rows"] if "distances" in r}
        require(len(stars) == cell["paired"], "LMC_HOLDOUT_IDENTITIES")
        catalog.append((key, stars))
    require(len(catalog) == 4 and sum(len(s) for _, s in catalog) == 129, "LMC_ASTROMETRY")
    from itertools import combinations
    pair_intersections = [dict(edges=[a, b], commonStars=len(s & t))
                          for (a, s), (b, t) in combinations(catalog, 2)]
    require(sorted(r["commonStars"] for r in pair_intersections) == [5, 10, 10, 15, 15, 15]
            and len({frame for key, _ in catalog for frame in (key[0], key[2])}) == 4, "LMC_JOINT_SUPPORT")
    dependencies = parent["dependencies"]
    limits = [
        "The separate 47 Tuc reference visit tests the same dither bank, with only two frames meeting the common-source floor.",
        "LMC is a separate dither bank; exact common support depends on admitting unique detector transitions.",
        "The LMC residual stress perturbs one exposure per scenario. No two accepted pairwise residual cohorts meet a 20-star joint floor.",
        "Native matched-scale CFA reconstruction and independent scientific closure remain open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V306", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(wfc47Tuc=dict(singleVisitReplayed=True, separateAnchorFixed7=cross_cases),
            lmc=dict(weightedPassSameQuartet=totals[:-1], weightedPassFive=totals[-1],
                     weightedPassSeparateQuartetPerChip=73, supportByPlane=common,
                     fiveP10MinusBestQuartetP90=margins, jointPairIntersections=pair_intersections,
                     jointFloorStars=20, qualifyingJointPairs=0), limits=limits)))
    links = {
        "CFA_DITHER_DRIZZLE/2": ["wfcSingle", "wfcCrossVisit", "lmcSupport", "lmcStress", "lmcCentroids"],
        "CFA_DITHER_DRIZZLE/3": ["lmcSupport", "lmcStress"],
    }
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV306" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV306"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V306", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV306=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV306"]
    del reverse["reconciliationV306"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v306.json", knowledge),
                        ("rendiconto-v306.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
