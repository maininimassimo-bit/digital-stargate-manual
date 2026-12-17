"""Check whether A826 OH contrasts depend on particular IFUs."""
from itertools import combinations
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7"


def summarize(values):
    base = median(values)
    result = {"equalIfuMedian": base, "positiveIfus": sum(x > 0 for x in values)}
    for omit in (1, 2, 4):
        estimates = []
        ids = range(len(values))
        for excluded in combinations(ids, omit):
            excluded = set(excluded)
            estimates.append(median(v for i, v in enumerate(values) if i not in excluded))
        result[f"omit{omit}"] = {"subsets":len(estimates), "min":min(estimates), "max":max(estimates),
                                 "positive":sum(x>0 for x in estimates)}
    return result


def main():
    infile, output = map(Path, sys.argv[1:])
    raw = infile.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen A826 rollup changed")
    source = json.loads(raw)
    ids = list(range(1, 25))
    if source["ifus"] != ids or not source["completeIfuCoverage"]:
        raise ValueError("Expected complete IFU coverage")
    by_offset = source["byOffsetAngstrom"]
    offsets = ("-8", "0", "8")
    keys = sorted(by_offset["0"])
    result = {}
    for key in keys:
        values = {}
        for offset in offsets:
            summary = by_offset[offset][key]["byIfu"]
            if set(summary) != set(map(str, ids)) or any(row["n"] <= 0 for row in summary.values()):
                raise ValueError(f"{key} at {offset}: incomplete slices")
            values[offset] = [summary[str(i)]["median"] for i in ids]
        adjusted = [middle-(left+right)/2 for left, middle, right in zip(*(values[k] for k in offsets), strict=True)]
        result[key] = {"central":summarize(values["0"]),
                       "leftSide":summarize(values["-8"]),
                       "rightSide":summarize(values["8"]),
                       "centralMinusMeanSidebandMedians":summarize(adjusted)}
    report = {"schema":"BKL046_A826_OH_IFU_DELETION_SENSITIVITY_V1",
              "sourceSha256":PIN,"ifuCount":24,"comparisons":result,
              "subsetsAreSensitivityTestsNotReplicates":True,
              "scientificEquivalenceVerified":False}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
