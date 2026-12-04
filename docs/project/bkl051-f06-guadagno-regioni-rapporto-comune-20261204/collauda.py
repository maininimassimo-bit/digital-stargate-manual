"""Check common-ratio bounds and synthetic full-frame nonuniformity."""
from fractions import Fraction
import json
from pathlib import Path
from random import Random
import sys

from regioni import classify, compare, relative_bounds


def value(stats, q):
    a, b, x, y, z = stats
    return (x-2*y*q+z*q*q)/(a+b*q*q)


def algebra():
    rng = Random(4858)
    for _ in range(72):
        region, reference = (tuple(Fraction(rng.randrange(*range_)) for range_ in
             ((10, 100), (10, 100), (100, 800), (-20, 20), (100, 800))) for _ in range(2))
        a, b = Fraction(7, 11), Fraction(15, 11)
        low, high = relative_bounds(region, reference, a, b)
        for i in range(151):
            q = a+i*(b-a)/150
            x, y = value(region, q), value(reference, q)
            assert low <= 2*(x-y)/(x+y) <= high
    same = tuple(map(Fraction, (70, 50, 90, 30, 100)))
    a, b = Fraction(1, 2), Fraction(3, 2)
    assert value(same, a) != value(same, b)
    assert relative_bounds(same, same, a, b) == (0, 0)
    assert classify(Fraction(-1, 80), Fraction(1, 8), Fraction(1, 20)) == "INCONCLUSIVE_OVER_RATIO_RANGE"
    return 72*151+2


def frames(seed, anomaly, np):
    rng = np.random.default_rng(seed)
    shape = 2160, 2752
    source = np.linspace(3000, 14000, shape[1], dtype=np.float32)[None, :]
    gain = np.full(shape, 1.6, dtype=np.float32)
    if anomaly:
        gain[952:1208, 1248:1504] = 1.83
    zero = 1800 + np.linspace(-45, 45, shape[0], dtype=np.float32)[:, None]

    def capture(illumination):
        photons = rng.poisson(source*illumination, size=shape).astype(np.float32) if illumination else 0
        dark = rng.poisson(1.7, size=shape).astype(np.float32)
        noise = rng.normal(0, 6, size=shape).astype(np.float32)
        return np.rint(zero + gain*(photons+dark+noise)).astype(np.uint16)

    return (capture(1.2), capture(1)), (capture(0), capture(0))


def numeric(np):
    observations = []
    for seed, anomaly in ((44618, False), (99524, True)):
        flat, dark = frames(seed, anomaly, np)
        report = compare(flat, dark, Fraction("1.199"), Fraction("1.201"), Fraction(1, 25), np)
        by_name = {r["region"]: r["decision"] for r in report["regions"]}
        if anomaly:
            assert by_name.pop("GRID-952-1248") == "OUTSIDE_FOR_ALL_RATIOS"
        assert set(by_name.values()) == {"WITHIN_FOR_ALL_RATIOS"}
        observations.append(dict(anomalyInjected=anomaly, comparison=report))
    return observations


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    import numpy as np
    report = dict(exactChecks=algebra(), observations=numeric(np), syntheticFullFrame=True,
                  scientificQualified=False)
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)
    print(json.dumps(dict(exactChecks=report["exactChecks"], cases=len(report["observations"]))))
