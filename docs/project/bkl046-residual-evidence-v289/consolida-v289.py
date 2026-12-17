"""Bind the CFA phase, photometry and noise evidence to the BKL-046 ledger."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "aaecbf546746f5c33f074a8c5d4c91e9cbd5f90ef3f44c712f334c42e24b7c57"
GEOMETRY = ("phase", "bayer", "order", "covariance", "mse")
REAL = ("m8m20", "ic1805")
LINKS = {
    "CFA_DITHER_DRIZZLE/1": ["syntheticCoverageAndOrder"],
    "CFA_DITHER_DRIZZLE/2": ["observedPhase"],
    "CFA_DITHER_DRIZZLE/3": ["syntheticCoverageAndOrder"],
    "CFA_DITHER_DRIZZLE/4": ["syntheticCoverageAndOrder", "realRggbTransfer"],
    "NOISE_FLUX/1": ["syntheticApertureNoise"],
    "NOISE_FLUX/3": ["syntheticApertureNoise"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": ["observedPhase", "syntheticCoverageAndOrder",
                                                 "syntheticApertureNoise", "realRggbTransfer"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": ["observedPhase", "syntheticCoverageAndOrder",
                                                 "syntheticApertureNoise", "realRggbTransfer"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": ["observedPhase", "syntheticCoverageAndOrder",
                                                "syntheticApertureNoise", "realRggbTransfer"],
}

def demand(condition, message):
    if not condition:
        raise ValueError(message)

def read_pin(path, expected):
    data = path.read_bytes()
    demand(sha256(data).hexdigest() == expected, f"Changed bytes: {path.name}")
    return data

def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()

def main(index, inputs, out):
    sources = json.loads(read_pin(index, INDEX).decode("utf-8-sig"))
    raw = {name: read_pin(inputs / entry["leaf"], entry["sha256"]) for name, entry in sources.items()}
    plain_order = gzip.decompress(raw["order"])
    demand(sha256(plain_order).hexdigest() ==
           "7fb6cb153c3b007add0ccc5313e8f7972c3d73df16439aae378e6f25ef339e27", "Changed uncompressed order")
    data = {n: json.loads(raw[n]) for n in raw if n not in ("method", "order")}
    data["order"] = json.loads(plain_order)
    ledger, parent = data["ledger"], data["knowledge"]
    demand(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V288" and
           parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V288" and
           ledger["knowledgeSha256"] == sources["knowledge"]["sha256"], "Changed parent binding")
    demand(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
           and len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
           and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
           and len(ledger["ownerCriteria"]) == 19
           and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
           and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
           and not parent["finalKnowledgeAccepted"] and parent["scientificClosures"] == 0,
           "Changed scientific or delivery status")

    def check_link(consumer, pin, producer):
        expected = sha256(plain_order).hexdigest() if producer == "order" else sources[producer]["sha256"]
        demand(data[consumer]["pins"][pin] == expected, f"Broken derivation: {consumer}/{producer}")

    for n in GEOMETRY[1:]:
        check_link(n, "phaseReport", "phase")
    for n in ("order", "covariance", "mse"):
        check_link(n, "directBayerReport", "bayer")
    for n in ("covariance", "mse"):
        check_link(n, "debayerComparisonReport", "order")
    check_link("mse", "covarianceReport", "covariance")
    check_link("ic1805", "comparison", "method")
    demand(all(data[n]["nativeExecutions"] == data[n]["scientificClosures"] == 0 for n in (*GEOMETRY, "m8m20"))
           and data["ic1805"]["pixInsightStarted"] is False and data["ic1805"]["admissionRequested"] is False,
           "Native scope changed")
    demand(all(data[n]["observedCfaData"] is False for n in GEOMETRY[1:])
           and data["m8m20"]["calibratedRawDataObserved"] is True, "Data domains changed")
    regions = [g["instrumentRegion"] for g in data["phase"]["groups"]]
    demand(len(set(regions)) == 3 and all([g["instrumentRegion"] for g in data[n]["groups"]] == regions
                                           for n in GEOMETRY[1:]), "Geometry roster differs")
    phase = [{key: g[key] for key in ("instrumentRegion", "allFramesUnflagged",
                                      "phaseQualityAtLeastPointOne", "stress")} for g in data["phase"]["groups"]]
    demand([g["allFramesUnflagged"] for g in phase] == [78, 86, 83]
           and [g["phaseQualityAtLeastPointOne"] for g in phase] == [40, 47, 35]
           and [g["stress"]["0.05"]["allCornerStressAtLeastPointOne"] for g in phase] == [13, 13, 0],
           "Four-frame denominator or result differs")
    demand([len(g["points"]) for g in data["covariance"]["groups"]] == [13, 15, 14]
           and data["mse"]["priorCovarianceReplayExact"] is True, "Noise lineage differs")
    demand(len(data["ic1805"]["rows"]) == 32 and len(data["m8m20"]["rows"]) == 53
           and data["m8m20"]["outputScaleNativePixels"] == data["ic1805"]["method"]["pixelScale"] == .5
           and data["m8m20"]["dropWidthNativePixels"] == data["ic1805"]["method"]["drop"] == .8,
           "Real cohort or scale differs")
    common = {}
    for n in REAL:
        common[n] = {}
        for cal, channels in data[n]["summary"].items():
            common[n][cal] = {}
            for channel, modes in channels.items():
                direct, debayer = modes["directCfa"], modes["debayerFirst"]
                count_key = "stars" if n == "ic1805" else "measuredStars"
                repeat_key = "p90HalfFluxDifferencePercent"
                demand(direct[count_key] == debayer[count_key], "Unmatched photometric sample")
                common[n][cal][channel] = {
                    "stars": direct[count_key], "directPercent": direct[repeat_key],
                    "debayerFirstPercent": debayer[repeat_key]
                }
        demand(all(common[n][cal]["B"]["debayerFirstPercent"] < common[n][cal]["B"]["directPercent"]
                   for cal in "AB"), "Blue transfer differs")
    demand(all(common["ic1805"][cal]["R"]["debayerFirstPercent"] < common["ic1805"][cal]["R"]["directPercent"]
               < 100 and common["m8m20"][cal]["R"]["directPercent"] <
               common["m8m20"][cal]["R"]["debayerFirstPercent"] for cal in "AB"), "Red sign differs")

    def summaries(n):
        return {g["instrumentRegion"]: g["summary"] for g in data[n]["groups"]}

    evidence = {
        "observedPhase": dict(regions=phase, sources=[sources["phase"]],
                              phaseCornersCertifiedBounds=False),
        "syntheticCoverageAndOrder": dict(coverage=summaries("bayer"), matchedScale=summaries("order"),
                                          sources=[sources[n] for n in ("bayer", "order")], measuredCfa=False),
        "syntheticApertureNoise": dict(covariance=summaries("covariance"), mse=summaries("mse"),
                                      sources=[sources[n] for n in ("covariance", "mse")],
                                      sensorOperatingThresholdQualified=False),
        "realRggbTransfer": dict(halfStackRepeatability=common, originalSummaries={
            n: data[n]["summary"] for n in REAL}, sources=[sources[n] for n in (*REAL, "method")],
            absoluteCalibrationQualified=False, realSensorCovarianceMeasured=False,
            pixInsightTransferQualified=False),
    }
    linked = set()
    for row in (*ledger["axes"], *ledger["ownerCriteria"]):
        criterion = row["id"]
        if criterion in LINKS:
            linked.add(criterion)
            row["additionalEvidenceV289"] = dict(references=LINKS[criterion], statusChanged=False)
    demand(linked == set(LINKS), "Unresolved criteria links")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V289", baseVersion=parent["baseVersion"],
                            delivery=parent["delivery"], parentSha256=sources["knowledge"]["sha256"],
                            additions=evidence, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V289", previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV289=dict(sources=sources, criteriaSupplemented=sorted(linked)))
    out.mkdir()
    for name, contents in (("conoscenza-v289.json", knowledge), ("rendiconto-v289.json", encode(ledger))):
        with (out / name).open("xb") as stream:
            stream.write(contents)
        print(name, sha256(contents).hexdigest())

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
