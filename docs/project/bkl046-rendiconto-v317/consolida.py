"""Reconcile M20 diffuse-background controls against the v316 residual ledger."""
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
    parent, previous = documents["knowledge"], documents["ledger"]
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in previous["axes"]}
    owners = {row["id"]: row for row in previous["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V316"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V316"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and len(axes) == len(previous["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(previous["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")

    ps1, shassa, supercosmos, footprint, pixels, contrast, leakage = (
        documents[key] for key in ("ps1", "shassa", "supercosmos", "footprint", "pixels", "contrast", "leakage"))
    require(all(item["nativeExecutions"] == item["scientificClosures"] == 0
                for item in (ps1, shassa, supercosmos, footprint, pixels, contrast, leakage)),
            "EVIDENCE_SCOPE")
    require(ps1["result"]["shassaPixels"] == shassa["result"]["commonShassaPixels"]
            == supercosmos["result"]["commonShassaPixels"] == 371
            and not ps1["calibratedRedContinuum"]
            and shassa["continuumMeasuredOffLine"] and shassa["sharedReductionWithShassaHalpha"]
            and supercosmos["independentSurvey"] and supercosmos["shortRedContainsHalpha"],
            "CONTINUUM_PROXIES")
    pair = footprint["result"]["bestPair"]
    support = pixels["result"]["quality"]["90"]
    ranks = contrast["measurements"]["90"]
    require(footprint["result"]["frozenZtfCells"] == 1576
            and pair["cellsAtLeast20of25"] == 1330
            and support["cells"] == 1315 and support["strictZtfAndPs1Cells"] == ranks["matchedGridCells"] == 1042
            and ranks["coarseShassaPixels"] == 325
            and not pixels["photometricContinuumQualified"] and not contrast["calibratedLineFlux"]
            and not leakage["calibratedDiffuseFlux"] and not leakage["measuredExposurePassband"]
            and leakage["observedSlopes"] == ranks["nativeNbPerRSlopesByHeldQuadrant"]
            and leakage["pins"]["contrasti.json"] == sources["contrast"][2]
            and len(leakage["rows"]) == 162,
            "VPHAS_CHAIN")

    def extent(items):
        return [min(items), max(items)]

    vphas_results = {}
    optical_results = {}
    for region in ("commonCenter/160px", "commonLowX/160px"):
        r = ranks["cases"][region]
        narrow = "ZTF-r/VPHAS-NB659"
        sh = "ZTF-r/SHASSA-Halpha"
        sv = shassa["result"]["cases"][region]["scores"]
        uv = supercosmos["result"]["cases"][region]["scores"]
        iv = ps1["result"]["cases"][region]["scores"]
        optical_results[region] = {
            "ps1I": [iv["plane"][sh]["rank"], iv["planeAndContinuumProxy"][sh]["rank"]],
            "shassaOffLine": [sv["plane"][sh+"-sm"]["rank"], sv["planeAndSHASSAContinuum"][sh+"-sm"]["rank"]],
            "ukstShortRed": [uv["plane"][sh+"-sm"]["rank"], uv["planeAndShortRed"][sh+"-sm"]["rank"]],
        }
        vphas_results[region] = dict(
            coarsePixels=r["coarsePixels"], narrowRanks=[r["plane"][narrow]["rank"], r["planeAndVphasR"][narrow]["rank"]],
            shassaRanks=[r["plane"][sh]["rank"], r["planeAndVphasR"][sh]["rank"]],
            omittedQuadrants=r["planeAndVphasR"][narrow]["omittedQuadrants"])
        require(min(vphas_results[region]["omittedQuadrants"]) < 0 <
                max(vphas_results[region]["omittedQuadrants"]), "QUADRANT_SENSITIVITY")

    supplemental = {
        "DIFFUSE_BACKGROUND/1": ["ps1", "shassa", "supercosmos", "footprint", "pixels", "contrast", "leakage"],
        "DIFFUSE_BACKGROUND/3": ["footprint", "pixels", "contrast"],
    }
    findings = dict(
        commonShassaPixelsForContinuumProxies=371,
        separateProxyRanks=optical_results,
        qualifyingVphasPair=pair,
        measuredVphasCellsAtConfidence90=support["cells"],
        strictCrossSurveyCellsAtConfidence90=ranks["matchedGridCells"],
        coarsePixelCount=ranks["coarseShassaPixels"],
        vphasHeldQuadrantRanks=vphas_results,
        modelScenarios=len(leakage["rows"]),
        modeledContinuumScaledSubtractedLineFraction=extent(
            [x["fractionLineRemovedByContinuumMatchedScaling"] for x in leakage["rows"]]),
        modeledEmpiricalScaledSubtractedLineFraction=extent(
            [v for x in leakage["rows"] for v in x["fractionsLineRemovedByObservedSlopes"]]),
        limits=[
            "Continuum tracers disagree. SHASSA shares a reduction with its line image and both UKST Short Red and VPHAS r include H-alpha.",
            "The simulated line subtraction fraction does not transform a rank correlation into a flux fraction.",
            "Confidence thresholds change coverage. The strictest threshold has far fewer cells and does not provide equivalent support.",
        ],
        nextTest="Use paired known-signal injections on identical held-out support to measure preservation with line leakage, continuum-color variation, and independent spatial morphologies. Verify an off-line red continuum and the response at the exposure CCDs before any scientific promotion.",
    )
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V317",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(m20ContinuumValidation=findings)))
    ledger = deepcopy(previous)
    for axis in ledger["axes"]:
        if axis["id"] in supplemental:
            require("additionalEvidenceV317" not in axis, "EXISTING_EVIDENCE")
            axis["additionalEvidenceV317"] = dict(references=supplemental[axis["id"]], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V317", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV317=dict(sources=sources, criteriaSupplemented=list(supplemental),
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in supplemental:
            del axis["additionalEvidenceV317"]
    del reverse["reconciliationV317"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v317.json", knowledge), ("rendiconto-v317.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
