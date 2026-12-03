from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from statistics import correlation, median
import sys


def load(path, pin=None):
    raw = Path(path).read_bytes()
    digest = sha256(raw).hexdigest()
    if pin and digest != pin:
        raise ValueError(f"Unexpected digest for {path}")
    return json.loads(raw), digest


def epoch(name):
    return name.split("-")[0]


def ranks(values):
    result = [0] * len(values)
    order = sorted(range(len(values)), key=values.__getitem__)
    start = 0
    while start < len(order):
        stop = start + 1
        while stop < len(order) and values[order[stop]] == values[order[start]]:
            stop += 1
        for position in order[start:stop]:
            result[position] = (start + stop - 1) / 2
        start = stop
    return result


def compare(rows, names, shared):
    profiles = [ranks(column) for column in zip(*rows, strict=True)]
    sm = [i for i, name in enumerate(names[:-4]) if epoch(name) in shared]
    de = list(range(len(names) - 4, len(names)))
    pairs = {
        "cross": product(sm, de),
        "decam": combinations(de, 2),
        "skyMapper": combinations(sm, 2),
    }
    return {
        label: sorted(
            (
                [epoch(names[i]), epoch(names[j]), correlation(profiles[i], profiles[j])]
                for i, j in group
            ),
            key=lambda row: row[:2],
        )
        for label, group in pairs.items()
    }, [
        correlation(profiles[i], profiles[j]) for i, j in product(sm, de)
    ]


def describe(values):
    return dict(min=min(values), median=median(values), max=max(values)) if values else None


def summary(patches):
    out = {}
    for key in ("cross", "decam", "skyMapper"):
        center = [median(r[2] for r in patch["center"][key]) for patch in patches if patch["center"][key]]
        outer = [median(r[2] for r in patch["outer"][key]) for patch in patches if patch["outer"][key]]
        out[key] = dict(
            center=describe(center),
            outer=describe(outer),
            outerMinusCenter=describe([b - a for a, b in zip(center, outer, strict=True)]),
        )
    return out


def main(args):
    center, ch = load(args[0], "c39ad9cf7d854c439bceab8dcefae954894fe04ccd1a179f87fafbae4c28ac56")
    outer, oh = load(args[1], "5b28b3f0efe0321d006ca11a2171ddc0aa246ee0d0b4eccf7e8e6f5b3ba32af4")
    matched, mh = load(args[2], "ffedad629aa0834c397d16500d86d6813b422192e85afec3b929c91006d4c300")
    exposure_report, eh = load(args[3], "a7e6042d2bfc1ae971bceb9cf214f869affeaa8fed6a758a8eac015fc56e1fbd")
    fields = {}
    for name in ("Orion", "M20"):
        central, peripheral = center["fields"][name], outer["fields"][name]
        central_names = central["exposureOrder"]
        peripheral_names = exposure_report["fields"][name]["exposures"]
        shared = set(peripheral["sharedSkyMapperExposureIds"])
        if central_names[-4:] != peripheral_names[-4:]:
            raise ValueError("DECam exposure mismatch")
        index = {tuple(row["tile"]): row["medianByExposure"] for row in central["tiles"]}
        expected = {tuple(row["patch"]): row for row in matched["fields"][name]}
        patches = []
        for raw in peripheral["patches"]:
            key = tuple(raw["patch"])
            if key not in expected:
                if raw["rawMatchedEpochs"] is not None:
                    raise ValueError("Missing prior comparison")
                continue
            prior = expected.pop(key)
            support = [row["tile"] for row in raw["subtiles"]]
            if len(support) != prior["subtiles"]:
                raise ValueError("Support mismatch")
            a, ac = compare([index[tuple(k)] for k in support], central_names, shared)
            b, bc = compare([row["medianByExposure"] for row in raw["subtiles"]], peripheral_names, shared)
            for new, old in ((ac, prior["center"]), (bc, prior["outer"])):
                if any(abs(x - y) > 1e-12 for x, y in zip(new, old, strict=True)):
                    raise ValueError(f"Prior comparison mismatch {name} {key}")
            gaps = {}
            for region, row in (("center", a), ("outer", b)):
                if row["skyMapper"]:
                    med = {k: median(r[2] for r in v) for k, v in row.items()}
                    gaps[region] = med["cross"] - min(med["decam"], med["skyMapper"])
            patches.append(dict(patch=raw["patch"], support=support, center=a, outer=b, crossMinusMinWithin=gaps))
        if expected or not patches:
            raise ValueError("Patch set mismatch")
        fields[name] = dict(
            exposuresCenter=central_names,
            exposuresOuter=peripheral_names,
            sharedSkyMapperEpochs=sorted(shared),
            patches=patches,
            summariesOfPatchMedians=summary(patches),
        )
    result = dict(
        schema="BKL046_SKYMAPPER_DECAM_EPOCH_REPEATABILITY_V1",
        inputSha256=dict(center=ch, outer=oh, matchedCross=mh, outerExposures=eh),
        fields=fields,
        scientificClosures=0,
        pixInsightStarted=False,
    )
    with Path(args[4]).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps({key: value["summariesOfPatchMedians"] for key, value in fields.items()}))


if __name__ == "__main__":
    main(sys.argv[1:])

