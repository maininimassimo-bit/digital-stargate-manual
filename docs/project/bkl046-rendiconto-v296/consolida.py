"""Reconcile pinned offline BKL-046 evidence without closing criteria."""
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


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n").encode()


def consolidate(base, destination):
    pins = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected_hash) in pins.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == expected_hash, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in ledger["axes"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V295"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V295"
            and ledger["knowledgeSha256"] == pins["knowledge"][2]
            and ledger["coverage"] == coverage
            and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    for key in ("m51", "coefficients", "reconciliation", "bounds", "covariance"):
        require(documents[key]["nativeExecutions"] == documents[key]["scientificClosures"] == 0,
                "SCOPE:" + key)
    m51 = documents["m51"]
    original = m51["results"]["rectangularNominal"]

    def deltas(reference, model):
        return [v for family in ("east-west", "north-south")
                for v in reference[model][family]["uniqueStarOutOfRegionDeltaMag"]]

    shared = deltas(original, "sharedLinear")
    require(m51["fixedStars"] == 58 and m51["firstFrameOnlyFit"]
            and m51["laboratoryResponseFromDifferentOpticalTrain"]
            and m51["previousRectangleAndLabHashSplitsReplayed"]
            and m51["previousRectangleSpatialFoldsReplayed"]
            and len(shared) == 6 and all(v < 0 for v in shared), "M51_SHARED")
    for model in ("unitMean", "unitMedian"):
        require([v < 0 for v in deltas(original, model)] == [False, False, True] * 2, "M51_FIXED")
    for name in set(m51["spectralReferences"]) - {"rectangularNominal"}:
        for model in ("unitMean", "unitMedian", "sharedLinear", "separateLinear"):
            lab = deltas(m51["results"][name], model)
            require(len(lab) == 6 and all(v < 0 for v in lab), "M51_LAB")
    require(len(m51["spectralReferences"]) == 4, "M51_REFERENCE_SCOPE")
    coefficients, reconstructed = documents["coefficients"], documents["reconciliation"]
    require(coefficients["expected"] == {"IC1805": 22, "M8M20": 39}
            and len(coefficients["responses"]) == 1
            and coefficients["responses"][0]["coefficientArraysVerified"]
            and reconstructed["observedSources"] == 61
            and max(reconstructed["independentProjectionRelativeL2Max"].values()) < 6e-16
            and not reconstructed["exactArchiveDrawsRecovered"], "GAIA_REFERENCE")
    bounds = documents["bounds"]
    sony = bounds["fields"]["M8M20"]["models"]["pixSonyQE_UVIR_LPro"]["A"]["sharedCfaOffset"]
    corner = max(sony["boxes"]["1.0"]["pairedCoherentCorners"])
    require(bounds["archivedColorReferenceReplayed"] and not bounds["confidenceCoverageEstimated"]
            and sony["centralDelta"] < 0 < corner, "GAIA_BOX_COUNTEREXAMPLE")
    propagated = documents["covariance"]
    cells = {}
    for field, preference in (("IC1805", "directPreferred"), ("M8M20", "debayerPreferred")):
        fit = propagated["fields"][field]["models"]
        checks = [cell["simulation"]["fullCovariance"] for model in fit.values()
                  for profile in model.values() for cell in profile.values()]
        require(len(checks) == 8 and all(x["draws"] == x[preference] == 8192 for x in checks),
                "GAIA_SIMULATION:" + field)
        cells[field] = len(checks)
    require(propagated["gaussianIndependentSourcesAssumed"]
            and propagated["comparisonKeepsReferencesSeparate"], "GAIA_CONDITIONAL")
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V296", baseVersion=parent["baseVersion"],
        parentSha256=pins["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0,
        additions={
            "m51SpatialTransfer": dict(sources=["m51"], gaiaMatches=58, sameSeriesOnly=True,
                nominalSharedSlopeBilinearLower=6, nominalSharedSlopeDeltaRangeMag=[min(shared), max(shared)],
                laboratoryResponseMeasuredOnTarget=False, fullQuadrantComparisonAvailable=False),
            "gaiaSpectra": dict(sources=["coefficients", "reconciliation"], validatedSources=61,
                exactArchivedMonteCarloDrawsRecovered=False),
            "cfaColorSensitivity": dict(sources=["bounds", "covariance"],
                explicitCornerCrossesZero=True, nominalDeltaMag=sony["centralDelta"], cornerDeltaMag=corner,
                formalDrawsPerStratum=8192, formalStrataPerField=cells,
                gaussianIndependentSourcesAssumed=True, confidenceCoverageEstimated=False),
        }))
    revisions = {
        "FILTER_COLOR/2": (["m51"], "Measure the effective response of the actual optical train before treating the proxy as calibrated."),
        "FILTER_COLOR/4": (["m51", "coefficients", "reconciliation", "bounds", "covariance"],
            "Freeze an independent acquisition with enough stars in all regions and test reference and common calibration systematics."),
        "CFA_DITHER_DRIZZLE/4": (["bounds", "covariance"],
            "Carry the field-specific color sensitivity to a qualified native comparison at matched angular scale with registration and coverage controls."),
    }
    for key, (references, next_check) in revisions.items():
        axis = axes[key]
        require("additionalEvidenceV296" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV296"] = dict(references=references, statusChanged=False, nextCheck=next_check)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V296", previousLedgerSha256=pins["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV296=dict(sources=pins, criteriaSupplemented=sorted(revisions)))
    reversed_ledger = deepcopy(ledger)
    for row in reversed_ledger["axes"]:
        row.pop("additionalEvidenceV296", None)
    del reversed_ledger["reconciliationV296"]
    for key in keys:
        if key in previous:
            reversed_ledger[key] = previous[key]
        else:
            del reversed_ledger[key]
    require(reversed_ledger == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v296.json", knowledge), ("rendiconto-v296.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))