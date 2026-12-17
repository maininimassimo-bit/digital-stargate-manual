from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PIN = "968bcf7f2acf49d105bad4ab90bdfba9472f63aa3584a93db1977b033bd6953d"


def main(report, source, output):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Integer oracle pin")
    oracle = {}
    exec(compile(raw, str(source), "exec"), oracle)
    cases = json.loads(report.read_bytes())
    totals = Counter()
    failures = []
    worst = {"overBound": 0}
    for case, regions in cases["results"].items():
        for region in regions:
            for axis in region["variances"]:
                expected = oracle["moments"](region["samples"], int(axis["integerTotal"]),
                                              int(axis["integerSquares"]))
                error = abs(expected["sampleVariance"] - axis["actualVariance"])
                over = error / expected["varianceTolerance"]
                observation = {"case": case, "region": region["region"], "axis": axis["axis"],
                               "overBound": over, "absoluteError": error,
                               "tolerance": expected["varianceTolerance"]}
                if over > worst["overBound"]:
                    worst = observation
                if over > 1:
                    failures.append(observation)
                totals["checked"] += 1
                totals["withinBound"] += int(over <= 1)
    result = {"sourceSha256": PIN, "nodeReportSha256": hashlib.sha256(report.read_bytes()).hexdigest(),
              "totals": totals, "outOfBound": failures, "worst": worst,
              "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
