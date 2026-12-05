"""Cross-match frozen Bayer parity and Gaia diagnostics without refitting."""
from hashlib import sha256
import json
from math import hypot, isfinite
from pathlib import Path
import sys

GREEN = "5aa721557e500f9fcb3ee03cfcb4f8a12c84a90797e9cdd425169cd8481f2588"
GAIA = "1670e598211ff0a4a87c217422a8f84905c62eab180f2c38cb7a7f40fcaf65aa"
LIMIT = 0.30
METRICS = ("gaiaReference", "gaiaTarget", "gaiaFrameDifferential", "detectorTarget")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path, pin, size):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, "FROZEN_REPORT_CHANGED")
    data = json.loads(raw)["rows"]
    indexed = {(x["member"], x["starOrdinal"]):x for x in data}
    require(len(data) == len(indexed) == size, "DUPLICATE_OR_MISSING_ASSOCIATION")
    return indexed


def percentile(values, proportion=0.90):
    values = sorted(values)
    position = (len(values)-1)*proportion
    lower = int(position)
    return values[lower] + (values[min(lower+1,len(values)-1)]-values[lower])*(position-lower)


def summarize(rows):
    good = [row for row in rows if row[2] <= LIMIT]
    high = [row for row in rows if row[2] > LIMIT]
    require(good and high, "PARITY_GROUP_EMPTY")
    output = {"targetStarPairs":len(rows), "lowDisagreement":len(good),
              "higherDisagreement":len(high), "lowFraction":len(good)/len(rows)}
    output["metrics"] = {
        label: {
            "allP90":percentile([row[3][col] for row in rows]),
            "lowP90":percentile([row[3][col] for row in good]),
            "higherP90":percentile([row[3][col] for row in high]),
            "lowWithinLimit":sum(row[3][col] <= LIMIT for row in good),
            "higherWithinLimit":sum(row[3][col] <= LIMIT for row in high),
        } for col,label in enumerate(METRICS)
    }
    return output


def omit_ranges(rows, dimension):
    """Report a deterministic sensitivity range rather than an independence claim."""
    effects = {label:[] for label in METRICS}
    for key in sorted({r[dimension] for r in rows}):
        reduced = summarize([row for row in rows if row[dimension] != key])
        for label, item in reduced["metrics"].items():
            effects[label].append(item["lowP90"]-item["higherP90"])
    return {name:[min(values),max(values)] for name,values in effects.items()}


def each_frame(rows):
    output = []
    for frame in sorted({r[0] for r in rows}):
        found = [r for r in rows if r[0] == frame]
        selected = [r for r in found if r[2] <= LIMIT]
        comparable = len(selected) >= 10
        output.append({"member":frame,"pairs":len(found),"selected":len(selected),
                       "minimumPairsForFrameComparison":10,
                       "allDifferentialP90":percentile([r[3][2] for r in found]),
                       "sameScopeLowDifferentialP90":percentile([r[3][2] for r in selected]) if comparable else None})
    return output


def main(green_path, gaia_path, out):
    green = load(green_path,GREEN,2003)
    gaia = load(gaia_path,GAIA,1123)
    require(set(gaia) <= set(green), "EXTERNAL_ASSOCIATION_OUTSIDE_PARITY_DOMAIN")
    rows = []
    for frame, star in sorted(gaia):
        key = frame,star
        values = gaia[key]["normsPx"]
        difference = green[key]["differenceXY"]
        require(len(values)==4 and all(isfinite(v) and v>=0 for v in values)
                and len(difference)==2 and all(isfinite(v) for v in difference),"RESIDUAL_DOMAIN")
        rows.append((frame,star,hypot(*difference),values))
    frames = sorted({row[0] for row in rows})
    require(len(frames)==38 and len({row[1] for row in rows})==42,"COVERAGE_CHANGED")
    by_frame = each_frame(rows)
    evaluated = [item for item in by_frame if item["sameScopeLowDifferentialP90"] is not None]
    result = {
        "schema":"BKL046_IC1805_PARITY_GAIA_CROSSCHECK_V1","thresholdPx":LIMIT,
        "greenReportSha256":GREEN,"gaiaReportSha256":GAIA,
        "joined":len(rows),"gaiaUnmatched":len(set(gaia)-set(green)),
        "greenWithoutGaia":len(set(green)-set(gaia)),
        "overall":summarize(rows),"first19Frames":summarize([r for r in rows if r[0] in frames[:19]]),
        "last19Frames":summarize([r for r in rows if r[0] in frames[19:]]),
        "lowMinusHigherP90LeaveOneStarOutPx":omit_ranges(rows,1),
        "lowMinusHigherP90LeaveOneFrameOutPx":omit_ranges(rows,0),
        "frames":by_frame, "framesEligibleWithParityCut":len(evaluated),
        "allFramesGaiaDifferentialWithinLimit":sum(x["allDifferentialP90"]<=LIMIT for x in by_frame),
        "eligibleFramesBeforeCutWithinLimit":sum(x["allDifferentialP90"]<=LIMIT for x in evaluated),
        "eligibleFramesAfterCutWithinLimit":sum(x["sameScopeLowDifferentialP90"]<=LIMIT for x in evaluated),
        "centroidsShared":True,"newNativeRuns":0,"scientificClosures":0,
    }
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
