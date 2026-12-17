"""Estimate and check photometric rescaling with entirely held-out CCDs."""
from hashlib import sha256
import json
from math import exp, isclose, isfinite, log, sqrt
from pathlib import Path
from statistics import NormalDist, median
import sys

PLAN = "2a4aa661bcad833b952c36bfc57aca056c588c184601b3abe68b0f69dddad32c"
GAUSSIAN_MEDIAN_ABS = NormalDist().inv_cdf(.75)


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected bytes: {path.name}")
    return json.loads(raw)


def save(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw


def scale(rows):
    assert rows and all(r["fluxA"] > 0 and r["fluxB"] > 0 for r in rows)
    return exp(median(log(r["fluxA"]/r["fluxB"]) for r in rows))


def relative(row, multiplier):
    a, b = row["fluxA"], multiplier * row["fluxB"]
    assert a > 0 and b > 0
    return (a-b)/((a+b)/2)


def var_at_scale(tile, multiplier):
    value = (tile["varA"] + multiplier**2*tile["varB"] - 2*multiplier*tile["cross"])/2
    assert value > 0 and isfinite(value)
    return value


def floor_from_nested(training):
    interpolations = []
    for values in training.values():
        others = [row for group in training.values() if group is not values for row in group]
        assert values and others
        factor = scale(others)
        interpolations.extend(relative(row, factor)/sqrt(2) for row in values)
    return median(abs(x) for x in interpolations)/GAUSSIAN_MEDIAN_ABS


def heldout(field, groups, noise_tiles):
    result = []
    for ccd, test in sorted(groups.items()):
        train = {k:v for k,v in groups.items() if k != ccd}
        assert all(row["ccd"] != ccd for group in train.values() for row in group)
        factor = scale([row for group in train.values() for row in group])
        floor = floor_from_nested(train)
        for old in test:
            calibrators = [noise_tiles[tuple(key)] for key in old["calibrators"]]
            assert len(calibrators) == 4
            before = median(var_at_scale(tile,1) for tile in calibrators)
            assert isclose(before,old["localVariance"],rel_tol=1e-11)
            corrected = median(var_at_scale(tile,factor) for tile in calibrators)
            mean = (old["fluxA"] + factor*old["fluxB"])/2
            delta = (old["fluxA"] - factor*old["fluxB"])/sqrt(2)
            guess = corrected + (mean*floor)**2
            result.append({"sourceId":old["sourceId"],"field":field,"ccd":ccd,
                           "calibrationCCDs":sorted(train),"calibrationStars":sum(map(len,train.values())),
                           "scale":factor,"relativeFloor":floor,"gaiaBin":old["bin"],
                           "rawFractionalDifference":relative(old,1),
                           "correctedFractionalDifference":relative(old,factor),
                           "rawZSquared":old["delta"]**2/before,"correctedBackgroundZSquared":delta**2/corrected,
                           "empiricalTotalZSquared":delta**2/guess})
    return result


def summary(rows):
    sigmas = ("rawZSquared","correctedBackgroundZSquared","empiricalTotalZSquared")
    before = [r["rawFractionalDifference"] for r in rows]
    after = [r["correctedFractionalDifference"] for r in rows]
    return {"scored":len(rows),"rawAbsoluteMedian":median(map(abs,before)),
            "correctedAbsoluteMedian":median(map(abs,after)),
            "rawSignedMedian":median(before),"correctedSignedMedian":median(after),
            "withinTwoSigma":{name:sum(r[name]<=4 for r in rows) for name in sigmas}}


def main(root, photo, noise):
    plan = pinned(root/"protocollo.json",PLAN)
    stars = pinned(photo,plan["stellarDetailsSha256"])
    tiles = pinned(noise,plan["maskedTilesSha256"])["fieldMeasurements"]
    proofs=[]; results=[]
    for field in plan["fields"]:
        all_rows = stars[field]
        rows = [r for r in all_rows if r["fluxA"] > 0 and r["fluxB"] > 0]
        ids = [r["sourceId"] for r in rows]
        assert len(ids) == len(set(ids))
        groups = {ccd:[r for r in rows if r["ccd"] == ccd] for ccd in plan["ccd"]}
        assert all(groups.values()) and sum(map(len,groups.values())) == len(rows)
        noise_tiles = {(t["ccd"],*t["center"]):t["apertures"]["7"] for t in tiles[field]["tiles"]}
        test = heldout(field,groups,noise_tiles)
        assert len(test) == len(rows)
        by_ccd = [dict(ccd=ccd,scale=test_ccd[0]["scale"],relativeFloor=test_ccd[0]["relativeFloor"],
                       **summary(test_ccd)) for ccd in plan["ccd"]
                  if (test_ccd:=[r for r in test if r["ccd"] == ccd])]
        results.append(dict(field=field,positiveFluxExcluded=len(all_rows)-len(rows),
                            byCCD=by_ccd,**summary(test)))
        proofs.extend(test)
    save(root/"riscontro.json",proofs)
    save(root/"riepilogo.json",{"schema":plan["schema"],"protocolSha256":PLAN,
         "fields":results,"scientificClosure":False,"pixInsightStarted":False})


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
