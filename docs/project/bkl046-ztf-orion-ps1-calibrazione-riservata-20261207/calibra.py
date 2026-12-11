import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

PINS = {
    "stars": "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6",
    "ps1": "98b85bc4c4ccfad644f0db1cec28b6ba984c7e6acba714350ad05bd5a76008b3",
}
METHODS = ("empirical", "gaussian")


def checked(path, key):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"{key} source changed")
    return raw


def summary(values):
    return dict(median=median(values), medianAbsolute=median(abs(value) for value in values))


def examine(pairs, catalogue, coordinates):
    ids = set.intersection(*(set(pair["byId"]) for pair in pairs))
    if len(ids) != 79:
        raise ValueError("Shared star roster differs")
    ranks = sorted(ids, key=lambda identifier: (float(catalogue[identifier][coordinates]), identifier))
    train_low, train_high = ranks[:len(ranks) // 2], ranks[len(ranks) // 2:]
    results = {}
    for label, train, held in (("low", train_low, train_high), ("high", train_high, train_low)):
        if not set(train).isdisjoint(held):
            raise ValueError("Overlapping star partitions")
        reports = []
        for pair in pairs:
            by_id = pair["byId"]
            by_method = {}
            for method in METHODS:
                def residual(identifier, visit):
                    row = by_id[identifier]
                    ps1 = float(catalogue[identifier]["rMeanPSFMag"])
                    if row["ps1r"] != ps1:
                        raise ValueError("PS1 roster mismatch")
                    return row[visit][method] - ps1

                offsets = {visit: median(residual(i, visit) for i in train)
                           for visit in ("first", "second")}
                original = {visit: [residual(i, visit) for i in held]
                            for visit in ("first", "second")}
                own = {v: [x - offsets[v] for x in values] for v, values in original.items()}
                transfer = {v: [x - offsets[peer] for x in original[v]]
                            for v, peer in (("first", "second"), ("second", "first"))}
                different_raw = [b - a for a, b in zip(original["first"], original["second"], strict=True)]
                different_cal = [b - a for a, b in zip(own["first"], own["second"], strict=True)]
                by_method[method] = dict(offsets=offsets, versusPS1={
                    visit: {key: summary(values[visit]) for key, values in (
                        ("raw", original), ("sameExposureCalibration", own), ("otherExposureCalibration", transfer))}
                    for visit in ("first", "second")
                }, betweenVisits=dict(raw=summary(different_raw), calibrated=summary(different_cal)))
            reports.append(dict(visits=pair["visits"], fits=by_method))
        results[label] = dict(trainingIds=train, heldIds=held, pairs=reports)
    return results


def main(star_path, ps1_path):
    source = json.loads(checked(star_path, "stars"))
    if source["schema"] != "BKL046_ORION_REAL_STAR_PSF_REPEATABILITY_V1":
        raise ValueError("Unexpected stellar report")
    pairs = [dict(visits=pair["visits"], byId={row["id"]: row for row in pair["measurements"]})
             for pair in source["pairs"]]
    catalogue = {row["objID"]: row for row in csv.DictReader(StringIO(checked(ps1_path, "ps1").decode("utf-8-sig")))}
    cases = {axis: examine(pairs, catalogue, coordinate)
             for axis, coordinate in (("ra", "raMean"), ("dec", "decMean"))}
    return dict(schema="BKL046_ORION_PS1_HELDOUT_CALIBRATION_V1", pins=PINS, sharedStars=79,
                partitions=cases, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))