"""Reconcile M20 diffuse-background controls against the v317 residual ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V317"
            and previous["schema"] == "BKL046_RESIDUAL_LEDGER_V317"
            and previous["knowledgeSha256"] == sources["knowledge"][2]
            and previous["coverage"] == coverage
            and len(axes) == len(previous["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(previous["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not previous["completeGithubTransferVerified"]
            and not previous["finalKnowledgeAccepted"], "PARENT_SCOPE")

    names = ("coarseInjection", "pixelInjection", "aggregation", "transfer", "segment",
             "wham", "imagesI", "stars", "fixedMask")
    coarse, pixel, aggregation, transfer, segment, wham, images, stars, mask = (
        documents[name] for name in names)
    require(all(documents[name]["nativeExecutions"] == documents[name]["scientificClosures"] == 0
                for name in names), "EVIDENCE_SCOPE")

    def measured(rows):
        return [row for row in rows if row["status"] == "MEASURED"]

    require(len(coarse["cases"]) == 216 and len(measured(coarse["cases"])) == 90
            and len(pixel["cases"]) == 288 and len(measured(pixel["cases"])) == 204
            and aggregation["cases"]["medianMedian"] == pixel["cases"]
            and len(measured(aggregation["cases"]["meanMean"])) == 204
            and transfer["pins"]["BKL046-M20-VPHAS-Aggregazione-20261207/riscontro.json"] == sources["aggregation"][2]
            and len(measured(transfer["cases"])) == 204, "INJECTION_CHAIN")
    raw_cases = measured(aggregation["cases"]["meanMean"])
    corrected_cases = measured(transfer["cases"])
    identifiers = ("quadrant", "widthZtfPixels", "shape", "amplitudeNbAdu", "continuum", "leakage", "coarseSupport")
    require(all(all(a[k] == b[k] for k in identifiers)
                and abs(a["planePlusRFrozen"]["normalizedL2Error"] - b["metrics"]["zero"]["normalizedL2Error"]) <= 1e-14
                for a, b in zip(raw_cases, corrected_cases, strict=True)), "TRANSFER_CONTROLS")
    leakage_cases = [row for row in corrected_cases if row["leakage"] != "zero"]
    controls = [row for row in corrected_cases if row["leakage"] == "zero"]
    require(len(leakage_cases) == 136 and len(controls) == 68
            and all(row["metrics"]["mid162"]["withinFivePercentOnThreeLineMetrics"] for row in leakage_cases)
            and not any(row["metrics"]["mid162"]["withinFivePercentOnThreeLineMetrics"] for row in controls),
            "TRANSFER_DISCRIMINATORS")

    photometry, stellar, mask_result = images["result"], stars["result"]["0.6"], mask["result"]
    strip = wham["result"]
    require(segment["mapping"]["segment"] == "C" and segment["mapping"]["slot"] == 11
            and len(segment["mapping"]["ccdNumbersInPublishedLayout"]) == 8 and len(segment["segmentRows"]) == 162
            and not segment["localExposureThroughputMeasured"]
            and strip["exactEsoSearchProducts"] == 0 and not wham["fieldResolvedNiiMeasurement"]
            and photometry["threeBandCells"] == 1040 and photometry["shassaPixels"] == 323
            and stellar["stars"] == 4075 and not stars["diffuseContinuumFluxQualified"]
            and [mask_result[str(k)]["retainedCells"] for k in (1,2,4)] == [1040,1025,645]
            and not mask["completeRemovalOfStellarHalosVerified"], "OBSERVED_SUPPORT_CHAIN")
    a = stellar["aperture3"]["heldDetector"]["models"]
    beam = next(b for b in strip["beams"] if b["centerInNominalBeam"])
    apertures = {}
    four = mask_result["4"]
    for key in ("commonCenter/160px","commonLowX/160px"):
        r = [four[name]["cases"][key] for name in ("sameCellsUnmasked","masked")]
        require(r[0]["shassaPixels"] == r[1]["shassaPixels"], "MASK_MATCHED_SUPPORT")
        apertures[key] = dict(shassaPixels=r[1]["shassaPixels"], rankBeforeAndAfter=[
            x["scores"]["planeAndRI"]["NB659/ZTF-r"]["rank"] for x in r])

    def extent(items):
        return [min(items),max(items)]

    supplemental = {
        "DIFFUSE_BACKGROUND/1": list(names),
        "DIFFUSE_BACKGROUND/3": ["pixelInjection","aggregation","imagesI","stars","fixedMask"],
    }
    findings = dict(
        coarseMeasuredCases=len(measured(coarse["cases"])), nativePixelSampledCases=len(measured(pixel["cases"])),
        nativePixelSupportExclusions=len(pixel["cases"])-len(measured(pixel["cases"])),
        aggregationOnlyErrors={label:extent([row["nativeAggregationOnlyNormalizedL2Error"] for row in measured(rows)])
                               for label, rows in aggregation["cases"].items()},
        conditionalCorrection=dict(
            positiveCases=len(leakage_cases), negativeControls=len(controls),
            leakageErrorAfter=extent([row["metrics"]["mid162"]["normalizedL2Error"] for row in leakage_cases]),
            noLeakageErrorAfter=extent([row["metrics"]["mid162"]["normalizedL2Error"] for row in controls]),
            continuumOnlyErrorMaxAfter=max(row["metrics"]["mid162"]["continuumOnlyRelativeL2"] for row in corrected_cases)),
        segmentCLineAduRatioRange=segment["summaries"]["publishedSegmentC"]["rPerNbLineAdu"],
        whamVelocityConstraint=dict(beam=[beam["block"],beam["pointing"]],
                                    rayleigh=beam["windows"]["75"]["signedIntegralRayleigh"],
                                    lsrKmS=beam["windows"]["75"]["positiveWeightCentroidLsrKmS"],
                                    narrowResponseRatio=beam["windows"]["75"]["rPerNbLineAduByNarrowBandShift"]["0"]),
        commonVphasTripletCells=photometry["threeBandCells"],
        tripletCrossQuadrantSse={name:sum(row["narrowBandSse"] for row in folds)
                                for name,folds in photometry["unscaledNarrowBandResidualByQuadrant"].items()},
        stellarColorTransfer=dict(stars=stellar["stars"],medAbsMag=[a[k]["all"]["medianAbsoluteMag"] for k in ("0","1")],
                                   p90AbsMag=[a[k]["all"]["p90AbsoluteMag"] for k in ("0","1")]),
        heldSupportWithFourArcsecMask=four["retainedCells"],matchedMaskRank=apertures,
        limits=[
            "Fixed means preserve the injected line under aggregation but do not validate robustness or sky-background recovery.",
            "Transfer correction depends on real r-band line leakage, can amplify continuum residuals, and overcorrects the zero-leakage controls.",
            "The WHAM beam constrains velocities at a coarse scale. No field-resolved N II-to-H-alpha or calibrated diffuse continuum is available here.",
        ],
        nextTest="Use independent red continuum and spatially resolved line ratios to test the transfer on observed data before freezing an admitted PixInsight scientific run.",
    )
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V318",
                            baseVersion=parent["baseVersion"], parentSha256=sources["knowledge"][2],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(m20LineTransferAndContinuum=findings)))
    ledger = deepcopy(previous)
    for axis in ledger["axes"]:
        if axis["id"] in supplemental:
            require("additionalEvidenceV318" not in axis, "EXISTING_EVIDENCE")
            axis["additionalEvidenceV318"] = dict(references=supplemental[axis["id"]], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V318", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV318=dict(sources=sources, criteriaSupplemented=list(supplemental),
                                          dependencies=parent["dependencies"]))
    reverse = deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in supplemental:
            del axis["additionalEvidenceV318"]
    del reverse["reconciliationV318"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, raw in (("conoscenza-v318.json", knowledge), ("rendiconto-v318.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, digest(raw))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
