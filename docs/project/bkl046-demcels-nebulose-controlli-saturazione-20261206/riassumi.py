"""Summarize exposure-specific quality masks, including shared exposure IDs."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(source, expected, edge, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Detector report fingerprint differs")
    survey = json.loads(raw)
    assert len(survey["reports"]) == 3 and not survey["exactStackContributionListVerified"]
    edge_raw = edge.read_bytes()
    edge_digest = "ec1c17f5393e6c5eae1f4a98541d4d1fe7f2ddaf1e66c71be86f902e91ffbe78"
    if sha256(edge_raw).hexdigest() != edge_digest:
        raise ValueError("Detector-edge report fingerprint differs")
    update = json.loads(edge_raw)
    if update["originalReportSha256"] != expected:
        raise ValueError("Mismatched first-pass report")
    target_by_exposure = defaultdict(set)
    reports = []
    for target in survey["reports"]:
        observations = target["detectorMeasurements"]
        recovered = []
        if target["target"] == update["source"]:
            prior, = [item for item in observations if item["observation"] == update["observation"]]
            assert prior["failed"]["detail"] == "Insufficient detector margin for local audit"
            assert all("totalPixels" in item for item in update["apertures"])
            prior["measurement"] = {"maskAtNearestPixel": update["centralFlag"], "maskMetrics": update["apertures"],
                                    "exposureNumber": update["exposureNumber"]}
            recovered.append(prior["observation"])
        good = [row for row in observations if "measurement" in row]
        by_exp = defaultdict(list)
        for row in good:
            measurement = row["measurement"]
            target_by_exposure[measurement["exposureNumber"]].add(target["target"])
            by_exp[row["exposureSeconds"]].append(measurement)
        durations = []
        for seconds, measurements in sorted(by_exp.items()):
            eligible = [next(ap for ap in row["maskMetrics"] if ap["radiusArcsec"] == 1) for row in measurements]
            affected = [row["saturatedFlag3"] + row["bleedFlag4"] for row in eligible]
            fractions = [bad / row["totalPixels"] for bad, row in zip(affected, eligible, strict=True)]
            durations.append({
                "seconds": seconds, "examinedDetectors": len(measurements),
                "centralSaturated": sum(row["maskAtNearestPixel"] == 3 for row in measurements),
                "centralGoodFlagZero": sum(row["maskAtNearestPixel"] == 0 for row in measurements),
                "withSaturationOrBleedWithin1Arcsec": sum(bad > 0 for bad in affected),
                "fractionSaturatedOrBleedWithin1Arcsec": [min(fractions), max(fractions)],
            })
        differences = {row["detectorsContainingSource"][0]["actualFitsHduIndex"] -
                       row["archiveHduIndexReportedBySia"] for row in good}
        reports.append({
            "target": target["target"], "attemptedDetectors": len(observations),
            "examinedDetectors": len(good), "unmatchedWithoutSameVersion": len(target["unmatchedCandidates"]),
            "recoveredDetectorEdgeChecks": recovered,
            "failedDetectorChecks": [{"observation": row["observation"], "reason": row["failed"]["detail"]}
                                     for row in observations if "failed" in row and "measurement" not in row],
            "siaIndexDifferences": sorted(differences), "byExposureSeconds": durations,
        })
    result = {
        "schema": "BKL046_N662_THREE_INDEPENDENT_NEBULAE_SATURATION_SUMMARY_V1",
        "detectorReportSha256": expected, "edgeReportSha256": edge_digest,
        "distinctExposureNumbers": len(target_by_exposure),
        "examinedDetectorOccurrences": sum(row["examinedDetectors"] for row in reports),
        "exposuresSharedByTarget": {str(eid): sorted(names) for eid, names in sorted(target_by_exposure.items())
                                   if len(names) > 1},
        "reports": reports, "exactStackContributionListVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    source, expected, edge, output = sys.argv[1:]
    main(Path(source), expected, Path(edge), Path(output))

