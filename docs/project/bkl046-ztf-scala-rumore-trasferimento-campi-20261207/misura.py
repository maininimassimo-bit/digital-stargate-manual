from hashlib import sha256
import json
from math import isfinite, log
from pathlib import Path
from statistics import median
import sys

INPUTS = {
    "M20": ("cb46c7677d2dc9257e40c75e2f036c6b40deb9e623a62a0e51b108be1228a63b",
            ("bright", "dark"), ("brightGrid", "darkGrid"), 5, 332),
    "Orion": ("1f9d15c88fd0b2fdeab576438917b856cd2fa989a763978d03b7ab6b29ba3bc9",
              ("first", "second"), ("firstGrid", "secondGrid"), 2, 581),
}
WEIGHTS = ("equal", "inverseInputVariance")
METHODS = ("native", "stack")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path, field):
    expected, ids, grids, count, positions = INPUTS[field]
    raw = Path(path).read_bytes()
    check(sha256(raw).hexdigest() == expected, "Source digest drift: " + field)
    source = json.loads(raw)
    pairs = source["pairs"]
    check(source["identicalInputPixelsWithinReferenceGrid"]
          and source["nativeExecutions"] == source["scientificClosures"] == 0
          and len(pairs) == count and sum(p["commonPositions"] for p in pairs) == positions,
          "Cohort drift: " + field)
    nights = {str(pair[key])[:8] for pair in pairs for key in ids}
    check(len(nights) == 2 * count, "Shared field nights")
    return pairs, ids, grids, nights


def normalized(data, rank, weight, method):
    pairs, keys, grids, _ = data
    result = []
    for pair in pairs:
        dates = [str(pair[key]) for key in keys]
        grid = dict(zip(dates, grids, strict=True))[sorted(dates)[rank]]
        rows = pair["routes"][grid][weight]
        check(len(rows) == pair["commonPositions"], "Position count drift")
        values = [row[method + "Flux"] / row[method + "Sigma"] for row in rows]
        check(all(map(isfinite, values)), "Nonfinite score")
        center = median(values)
        scale = 1.4826 * median([abs(value - center) for value in values])
        check(scale > 0 and isfinite(scale), "Invalid scale")
        result.append((sorted(dates), values, scale))
    return result


def tails(scores, scale):
    return [sum(score <= -5 * scale for score in scores),
            sum(score >= 5 * scale for score in scores)]


def compare(train, held_out):
    factor = median(row[2] for row in train)
    rows = []
    for dates, scores, scale in held_out:
        rows.append(dict(exposures=dates, positions=len(scores), measuredScale=scale,
                         errorBefore=abs(log(scale)), errorAfter=abs(log(scale / factor)),
                         tailsBeforeNegativePositive=tails(scores, 1),
                         tailsAfterNegativePositive=tails(scores, factor)))
    return dict(trainingFactor=factor, heldOut=rows,
                improvedPairs=sum(r["errorAfter"] < r["errorBefore"] for r in rows),
                medianErrorBefore=median(r["errorBefore"] for r in rows),
                medianErrorAfter=median(r["errorAfter"] for r in rows))


def main(m20_path, orion_path):
    data = {"M20": read(m20_path, "M20"), "Orion": read(orion_path, "Orion")}
    check(data["M20"][3].isdisjoint(data["Orion"][3]), "Shared nights between fields")
    routes = {}
    for rank, grid in enumerate(("earlier", "later")):
        for weight in WEIGHTS:
            for method in METHODS:
                m20 = normalized(data["M20"], rank, weight, method)
                orion = normalized(data["Orion"], rank, weight, method)
                routes["/".join((grid, weight, method))] = {
                    "M20ToOrion": compare(m20, orion),
                    "OrionToM20": compare(orion, m20),
                }
    return dict(schema="BKL046_ZTF_BLANK_SCALE_CROSS_FIELD_V1", routes=routes,
                sources={name: row[0] for name, row in INPUTS.items()},
                uniqueNights=14, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), sort_keys=True, indent=2, allow_nan=False))