"""Bind the independent diffuse and raw-noise evidence to the BKL-046 ledger."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "be7e38ad8fa62a5326bc0f532a486640215d54a4f4ae3151239380fb1a67ec3e"
DIFFUSE = ("independentField", "donorOnlySignal", "singleNightRobustFit")
NOISE = ("pairedRawApertures", "overscanSensitivity", "varianceTransfer")
LINKS = {
    "DIFFUSE_BACKGROUND/1": DIFFUSE,
    "DIFFUSE_BACKGROUND/3": DIFFUSE,
    "NOISE_FLUX/2": NOISE,
    "NOISE_FLUX/3": NOISE,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": (*DIFFUSE, *NOISE),
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": (*DIFFUSE, *NOISE),
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": (*DIFFUSE, *NOISE),
}

def demand(valid, error):
    if not valid:
        raise ValueError(error)

def read(path, pin):
    raw = path.read_bytes()
    demand(sha256(raw).hexdigest() == pin, f"Changed bytes: {path.name}")
    return raw

def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()

def main(index, input_dir, output):
    sources = json.loads(read(index, INDEX).decode("utf-8-sig"))
    raw = {name: read(input_dir / row["leaf"], row["sha256"]) for name, row in sources.items()}
    for name in ("overscan", "transfer"):
        raw[name] = gzip.decompress(raw[name])
    data = {n: json.loads(value) for n, value in raw.items() if not n.endswith("Method")}
    ledger, parent = data["ledger"], data["knowledge"]
    demand(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V290"
           and parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V290"
           and ledger["knowledgeSha256"] == sources["knowledge"]["sha256"], "Prior knowledge binding differs")
    demand(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                       scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
           and len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
           and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
           and len(ledger["ownerCriteria"]) == 19
           and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
           and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
           and parent["scientificClosures"] == 0 and not parent["finalKnowledgeAccepted"], "Open scope differs")
    cygnus, spill, robust, aperture, overscan, transfer = (
        data[n] for n in ("cygnus", "spill", "robust", "raw", "overscan", "transfer"))
    demand(all(row["nativeExecutions"] == row["scientificClosures"] == 0 for row in
               (cygnus, spill, robust, aperture, overscan, transfer)), "Native status promoted")
    demand(spill["pins"]["cygnusResult"] == sources["cygnus"]["sha256"]
           and robust["pins"]["cygnusReport"] == sources["cygnus"]["sha256"]
           and robust["pins"]["donorDriver"] == sources["spillMethod"]["sha256"]
           and robust["pins"]["donorReport"] == sources["spill"]["sha256"], "Diffuse lineage differs")
    demand(overscan["pins"]["apertureReport"] == sources["raw"]["sha256"]
           and overscan["pins"]["apertureDriver"] == sources["rawMethod"]["sha256"]
           and transfer["pins"]["aperture"] == sources["raw"]["sha256"]
           and transfer["pins"]["overscan"] == sha256(raw["overscan"]).hexdigest(), "Raw noise lineage differs")

    demand(cygnus["cohort"]["instrumentGroup"] == [768, 2, 4]
           and cygnus["crossNightMasks"]["commonCells"] == 623
           and len(cygnus["cohort"]["nights"]) == 4 and not cygnus["maskParametersRetuned"]
           and spill["heldNightReceivesNoInjection"] and spill["supportDqFixedForAllComparisons"]
           and robust["usesNoOtherNightIntensities"], "Diffuse qualification differs")
    demand([row["stableCells"] for row in aperture["pairs"]] == [121, 115, 121]
           and [row["pairRefs"] for row in aperture["pairs"]] == [row["pairRefs"] for row in overscan["pairs"]]
           and aperture["varianceDenominatorUsesExactPixelsInCompleteApertures"]
           and overscan["overscanCalibrationAndMeasurementDisjoint"]
           and transfer["sameNightAndSectorExcludedFromDoubleHoldout"], "Noise qualification differs")

    counts = {}
    for shape, corrections in transfer["cases"].items():
        cases = [v for row in corrections.values() for v in row["scoresByNight"].values()]
        demand(len(cases) == 12, "Unexpected number of noise comparison cases")
        counts[shape] = {metric: sum(row["nightAndSectorHeldOut"][key] < row["white"][key] for row in cases)
                         for metric, key in (("p90", "p90AbsoluteLogError"), ("median", "medianAbsoluteLogError"))}
    demand(counts == {"1x8": {"p90": 11, "median": 12}, "8x1": {"p90": 6, "median": 4},
                      "4x4": {"p90": 10, "median": 12}, "8x8": {"p90": 10, "median": 5}}, "Noise comparisons differ")

    fields = ("Cygnus", "M20", "Orion")
    demand(set(fields) == set(spill["fields"]) == set(robust["fields"]), "Diffuse cohorts differ")

    def broad_cases(entry):
        return {field: {position: entry["fields"][field]["cases"][position]["4"] for position in
                        ("commonCenter/160px", "commonLowX/160px")} for field in fields}

    evidence = {
        "independentField": dict(sources=[sources["cygnus"]], cohort=cygnus["cohort"],
            commonDqCells=623, broadLowAmplitudeCases={
                k: cygnus["crossNightMasks"]["cases"][k]["4"] for k in ("commonCenter/160px", "commonLowX/160px")},
            nativeTransferVerified=False, blindToPixelDataDuringCohortSelection=True),
        "donorOnlySignal": dict(sources=[sources["spill"]], broadLowAmplitudeCases=broad_cases(spill),
                                heldNightIntensityIdentical=True, populationFalsePositiveRateEstimated=False),
        "singleNightRobustFit": dict(sources=[sources["robust"]], broadLowAmplitudeCases=broad_cases(robust),
                                    doesNotUseDonorNightIntensities=True, universalRecoveryVerified=False),
        "pairedRawApertures": dict(sources=[sources["raw"]], pairs=[
            dict(pairRefs=r["pairRefs"], stableCells=r["stableCells"], summary=r["summary"]) for r in aperture["pairs"]],
            skyAndElectronicCovarianceSeparated=False),
        "overscanSensitivity": dict(sources=[sources["overscan"]], pairs=[
            dict(pairRefs=r["pairRefs"], summary=r["summary"], heldOutOverscan=r["heldOutOverscan"])
            for r in overscan["pairs"]], physicalSensorParametersQualified=False),
        "varianceTransfer": dict(sources=[sources["transfer"]], improvedCasesByMetric=counts, casesPerShape=12,
                                 distinctNightPairs=3, distinctDetectorFieldAndBandVerified=False),
    }
    linked = set()
    for row in (*ledger["axes"], *ledger["ownerCriteria"]):
        criterion = row["id"]
        if criterion in LINKS:
            linked.add(criterion)
            row["additionalEvidenceV291"] = dict(references=LINKS[criterion], statusChanged=False)
    demand(linked == set(LINKS), "Unresolved criteria links")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V291", baseVersion=parent["baseVersion"],
                            delivery=parent["delivery"], parentSha256=sources["knowledge"]["sha256"],
                            additions=evidence, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V291", previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV291=dict(sources=sources, criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name, payload in (("conoscenza-v291.json", knowledge), ("rendiconto-v291.json", encode(ledger))):
        with (output / name).open("xb") as writer:
            writer.write(payload)
        print(name, sha256(payload).hexdigest())

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
