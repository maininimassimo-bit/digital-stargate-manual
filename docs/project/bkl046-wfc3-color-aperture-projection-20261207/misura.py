import json
import math
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean

PINS = {
    "GD153": "c08da38fbf87080791edbdf78b11b14f5255d63d917e4a42aafbc47c1c7b564d",
    "GRW70": "5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
}
VARIANTS = ("filter002", "qe002", "both002")
X, Y, Z = "F438W-F606W", "F606W-F814W", "F438W-F814W"
TOLERANCE = 1e-6


def subtract(first, second):
    return tuple(a - b for a, b in zip(first, second, strict=True))


def squared(vector):
    return math.fsum(value * value for value in vector)


def joint(colors, mode):
    x, y, z = (colors[c][mode] for c in (X, Y, Z))
    if not all(map(math.isfinite, (x, y, z))) or abs(x + y - z) > TOLERANCE:
        raise ValueError(f"Three-color closure failed for {mode}")
    return x / math.sqrt(2), (x + 2 * y) / math.sqrt(6)


def measure(paths):
    visits = defaultdict(list)
    for (star, pin), path in zip(PINS.items(), paths, strict=True):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Unexpected input: {star}")
        report = json.loads(raw)
        if report["scientificClosures"] or report["nativeExecutions"]:
            raise ValueError("Unexpected report scope")
        grouped = defaultdict(dict)
        for row in report["rows"]:
            key = row["chip"], row.get("physicalVisit", row["visit"]), row["visit"], row["radiusPx"]
            if row["color"] in grouped[key]:
                raise ValueError(f"Duplicate color for {key}")
            grouped[key][row["color"]] = row["epochResidualMmag"]
        for (chip, visit, dither, radius), small in grouped.items():
            if radius != 5:
                continue
            large = grouped[chip, visit, dither, 10]
            if set(small) != {X, Y, Z} or set(large) != {X, Y, Z}:
                raise ValueError(f"Incomplete color support for {visit}/{dither}")
            nominal5, nominal10 = joint(small, "official"), joint(large, "official")
            growth = subtract(nominal10, nominal5)
            variants = {}
            for mode in VARIANTS:
                residual5, residual10 = joint(small, mode), joint(large, mode)
                delta5 = squared(residual5) - squared(nominal5)
                delta10 = squared(residual10) - squared(nominal10)
                shift = subtract(residual5, nominal5)
                if math.hypot(*subtract(subtract(residual10, nominal10), shift)) > TOLERANCE:
                    raise ValueError(f"Response perturbation changed with radius for {visit}/{mode}")
                predicted = 2 * math.fsum(a * b for a, b in zip(growth, shift, strict=True))
                if abs((delta10 - delta5) - predicted) > TOLERANCE:
                    raise ValueError(f"Aperture decomposition failed for {visit}/{mode}")
                variants[mode] = dict(delta5=delta5, delta10=delta10, apertureProjection=predicted)
            visits[star, chip, visit].append(dict(dither=dither, apertureVectorMmag=growth, variants=variants))
    return visits


def classify(small, large):
    if abs(small) < TOLERANCE or abs(large) < TOLERANCE:
        return "tie_near_zero"
    if small < 0:
        return "variant_to_nominal" if large > 0 else "variant_both"
    return "nominal_to_variant" if large < 0 else "nominal_both"


def report(visits):
    cohorts = defaultdict(dict)
    for (star, chip, visit), dithers in sorted(visits.items()):
        if len(dithers) != (2 if star == "GD153" else 1):
            raise ValueError(f"Unexpected dither count for {visit}")
        entry = {}
        for mode in VARIANTS:
            small, large, shift = (
                mean(row["variants"][mode][field] for row in dithers)
                for field in ("delta5", "delta10", "apertureProjection")
            )
            entry[mode] = dict(delta5=small, delta10=large, apertureProjection=shift,
                               direction=classify(small, large))
        cohorts[f"{star}/UVIS{chip}"][visit] = dict(dithers=dithers, variantMeans=entry)
    expected = {"GD153/UVIS1": 2, "GRW70/UVIS1": 2, "GRW70/UVIS2": 6}
    if {k: len(v) for k, v in cohorts.items()} != expected:
        raise ValueError("Unexpected visit support")
    summary = {}
    for cohort, records in cohorts.items():
        summary[cohort] = {
            mode: {
                "mean5": mean(row["variantMeans"][mode]["delta5"] for row in records.values()),
                "mean10": mean(row["variantMeans"][mode]["delta10"] for row in records.values()),
                "switches": {v: row["variantMeans"][mode]["direction"] for v, row in records.items()
                             if row["variantMeans"][mode]["direction"] in ("variant_to_nominal", "nominal_to_variant")},
            }
            for mode in VARIANTS
        }
    return dict(schema="BKL046_WFC3_COLOR_APERTURE_PROJECTION_V1", inputs=PINS, cohorts=cohorts,
                summary=summary, scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    gd, grw, output = map(Path, sys.argv[1:])
    raw = (json.dumps(report(measure((gd, grw))), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
