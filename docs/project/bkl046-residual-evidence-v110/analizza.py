"""Assess field-pair, magnitude and CCD coverage with frozen training sensitivity."""
from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
from math import floor as lower, isclose, isfinite
from pathlib import Path
from statistics import mean, median
import sys

PLAN = "8eaa63c882bdb88cb238b6edc115976f1c5983c2c622b61a65c3b3e3fd69b211"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Unexpected input SHA-256 for {path.name}")
    return json.loads(raw)


def write(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return digest(raw)


def predict(row, coefficient):
    residual = row["fractionalAfter"] ** 2 / 2
    background_z2 = row["backgroundZSquared"]
    if residual == 0:
        assert background_z2 == 0
        return 0
    assert background_z2 > 0
    return residual / (residual / background_z2 + coefficient ** 2)


def coverage(rows, thresholds, z_squared):
    return {"n": len(rows), "within": {str(t): sum(z_squared(row) <= t*t for row in rows)
                                      for t in thresholds}}


def subset(rows, keys, thresholds):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in keys)].append(row)
    return [{**dict(zip(keys, labels, strict=True)),
             **coverage(group, thresholds, lambda row: row["transferredZSquared"]),
             "medianSignedFractionalDifference": median(row["fractionalAfter"] for row in group)}
            for labels, group in sorted(groups.items())]


def quantile(sorted_values, fraction):
    slot = (len(sorted_values) - 1) * fraction
    at = lower(slot)
    return sorted_values[at] + (slot - at) * (sorted_values[min(at+1, len(sorted_values)-1)]
                                              - sorted_values[at])


def main(source, plan_path, target):
    plan = read(plan_path, PLAN)
    inputs = plan["inputs"]
    data = read(source / "riscontro.json", inputs["riscontro.json"])
    before = read(source / "riepilogo.json", inputs["riepilogo.json"])
    fields = sorted(row["field"] for row in before["fields"])
    assert len(fields) == 4 and len(set(fields)) == 4 and len(data) == 562
    assert len({(row["field"], row["sourceId"]) for row in data}) == 562
    assert set(row["field"] for row in data) == set(fields)
    assert set(row["gaiaBin"] for row in data) == {0, 1}
    assert all(row["ccd"] not in row["trainingCCDs"] and row["trainingStars"] >= 12 for row in data)
    coefficients = before["priorFloors2013"]
    reference = before["frozenFloor2013"]
    assert len(coefficients) == 4 and all(isfinite(value) and value > 0 for value in coefficients.values())
    assert median(coefficients.values()) == reference and not before["transferredTermRefitOn2003"]
    assert all(isclose(predict(row, reference), row["transferredZSquared"],
                       abs_tol=1e-12, rel_tol=1e-12) for row in data)
    thresholds = plan["thresholds"]
    assert thresholds == [1, 2, 3]
    by_field = subset(data, ("field",), thresholds)
    established = {row["field"]: (row["scored"], row["withinTwoSigmaTransferred"]) for row in before["fields"]}
    assert all(established[row["field"]] == (row["n"], row["within"]["2"]) for row in by_field)
    sensitivity = []
    for excluded in sorted(coefficients):
        coefficient = median(value for key, value in coefficients.items() if key != excluded)
        sensitivity.append({"excludedTrainingPair": excluded, "coefficient": coefficient,
                            "overall": coverage(data, thresholds, lambda row: predict(row, coefficient)),
                            "byField": [{"field": f, **coverage([row for row in data if row["field"] == f],
                                                   thresholds, lambda row: predict(row, coefficient))}
                                        for f in fields]})
    pair_fractions = {str(t): [row["within"][str(t)] / row["n"] for row in by_field] for t in thresholds}
    rates = {}
    for t, fractions in pair_fractions.items():
        exact = sorted(mean(draw) for draw in product(fractions, repeat=len(fractions)))
        rates[t] = {"meanByPair": mean(fractions), "pairRange": [min(fractions), max(fractions)],
                    "descriptiveResampledRange95": [quantile(exact, 0.025), quantile(exact, 0.975)],
                    "orderedResamples": len(exact)}
    report = {"schema": plan["schema"], "axis": plan["axis"], "protocolSha256": PLAN,
              "inputs": inputs, "frozenTrainingCoefficient": reference,
              "overall": coverage(data, thresholds, lambda row: row["transferredZSquared"]),
              "backgroundOnly": coverage(data, thresholds, lambda row: row["backgroundZSquared"]),
              "byPair": by_field, "byMagnitude": subset(data, ("gaiaBin",), thresholds),
              "byDetector": subset(data, ("ccd",), thresholds),
              "byPairAndMagnitude": subset(data, ("field", "gaiaBin"), thresholds),
              "exploratoryPairAndDetector": subset(data, ("field", "ccd"), thresholds),
              "pairWeightedCoverage": rates, "trainingSensitivity": sensitivity,
              "newPairsObserved": 0, "targetEpochRefit": False,
              "scientificClosure": False, "pixInsightStarted": False}
    assert report["overall"]["within"]["2"] == 539 and report["backgroundOnly"]["within"]["2"] == 31
    print(write(target, report))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
