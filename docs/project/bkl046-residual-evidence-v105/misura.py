"""Replay sparse calibration on frozen paired-aperture measurements."""
from hashlib import sha256
from itertools import combinations
import json
from math import asin, cos, isfinite, radians, sin, sqrt, degrees
from pathlib import Path
from statistics import median
import sys

PLAN = "15c520c895a9938de0f5614c839406d02e3c639b6ab7eb7c0884687a63365c69"


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"Unexpected input bytes: {path.name}")
    return json.loads(raw)


def save(path, result):
    encoded = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(encoded)
    if path.read_bytes() != encoded:
        raise ValueError("Output readback differs")


def identity(item):
    return (item["ccd"], *item["center"])


def distance(a, b):
    ra, dec = map(radians, a)
    other_ra, other_dec = map(radians, b)
    haversine = sin((dec - other_dec) / 2)**2 + cos(dec) * cos(other_dec) * sin((ra - other_ra) / 2)**2
    return degrees(2 * asin(sqrt(max(0, min(1, haversine)))))


def pick(field, target, eligible, repeat, spacing, count):
    ordered = sorted(eligible, key=lambda item: digest(json.dumps(
        (field, identity(target), repeat, identity(item)), separators=(",", ":")).encode()))
    selected = []
    for item in ordered:
        if all(distance(item["sky"], chosen["sky"]) >= spacing for chosen in selected):
            selected.append(item)
            if len(selected) == count:
                break
    if len(selected) == count:
        assert all(distance(a["sky"], b["sky"]) >= spacing
                   for a, b in combinations(selected, 2))
    return selected


def main(root, source, output):
    plan = pinned(root / "protocollo.json", PLAN)
    report = pinned(source, plan["sourceSha256"])
    returned = []
    panels = []
    for field in plan["fields"]:
        tests = {p["side"]: {identity(row): row for row in p["rows"]}
                 for p in report["validation"] if p["field"] == field}
        if sorted(tests) != plan["apertures"] or any(set(v) != set(tests[1]) for v in tests.values()):
            raise ValueError("Aperture panels differ")
        tiles = {identity(row): row for row in report["fieldMeasurements"][field]["tiles"]}
        cohort = {key: tiles[key] for key in tests[1]}
        for key, item in cohort.items():
            for side, rows in tests.items():
                row = rows[key]
                values = [row["truth"], row["prediction"]["source-normalized_cross"]]
                if row["sky"] != item["sky"] or row["truth"] != item["apertures"][str(side)]["difference"] \
                        or any(not isfinite(v) or v <= 0 for v in values):
                    raise ValueError("Inconsistent tile or variance")

        scores = {(side, count): [] for side in plan["apertures"] for count in plan["budgets"]}
        rejected = 0
        for key, target in sorted(cohort.items()):
            band = key[2] // plan["detectorBandPixels"]
            eligible = [row for candidate, row in sorted(cohort.items())
                        if abs(candidate[2] // plan["detectorBandPixels"] - band) > plan["adjacentBandsExcluded"]
                        and distance(row["sky"], target["sky"]) >= plan["targetSeparationDegrees"]]
            selections = [pick(field, target, eligible, repeat, plan["minimumCalibrationSeparationDegrees"],
                               max(plan["budgets"])) for repeat in range(plan["repetitions"])]
            if any(len(group) < max(plan["budgets"]) for group in selections):
                rejected += 1
                continue
            assert all(target not in group for group in selections)
            transferred_at_one = tests[1][key]["prediction"]["source-normalized_cross"]
            panels.append({"field": field, "tile": key, "eligible": len(eligible),
                           "samples": [[identity(row) for row in group] for group in selections]})
            for side in plan["apertures"]:
                obs = tests[side][key]
                transferred = obs["prediction"]["source-normalized_cross"]
                direct_all = median(row["apertures"][str(side)]["difference"] for row in eligible)
                truth = obs["truth"]
                for count in plan["budgets"]:
                    ratios = []
                    for group in selections:
                        prefix = group[:count]
                        scaling = median(row["apertures"]["1"]["difference"] for row in prefix) / transferred_at_one
                        direct = median(row["apertures"][str(side)]["difference"] for row in prefix)
                        ratios.append({"transferred": transferred / truth, "scaleAtOne": transferred * scaling / truth,
                                       "localPerAperture": direct / truth, "localAll": direct_all / truth})
                    keys = list(ratios[0])
                    scores[(side, count)].append({
                        "tile": key, "truth": truth,
                        "error": {name: median(abs(sample[name]-1) for sample in ratios) for name in keys},
                        "ratio": {name: median(sample[name] for sample in ratios) for name in keys}
                    })
        for (side, count), rows in scores.items():
            if len(rows) != len(cohort) - rejected:
                raise ValueError("Unequal score panel")
            summary = {}
            if rows:
                for name in rows[0]["error"]:
                    summary[name] = {
                        "medianAbsoluteRelativeError": median(row["error"][name] for row in rows),
                        "medianPredictionRatio": median(row["ratio"][name] for row in rows),
                        "winsAgainstTransfer": sum(row["error"][name] < row["error"]["transferred"] for row in rows)
                    }
            returned.append({"field": field, "aperture": side, "budget": count, "eligibleBeforeGuards": len(cohort),
                             "scored": len(rows), "scores": summary, "details": rows})
    save(output / "riscontro.json", {"replays": panels, "scores": returned})
    save(output / "riepilogo.json", {"axis": plan["axis"], "protocolSha256": PLAN,
         "scientificClosure": False,
         "rows": [{k: v for k, v in item.items() if k != "details"} for item in returned]})


if __name__ == "__main__":
    main(Path(__file__).resolve().parent, *map(Path, sys.argv[1:]))
