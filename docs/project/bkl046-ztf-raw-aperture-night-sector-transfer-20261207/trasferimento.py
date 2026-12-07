"""Test whether empirical raw-aperture variance factors transfer across nights and detector sectors."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
import math

APERTURE = "823c4fd64e6078b84342b6bafcb6d6a13b94a4e6fbe9e99ac312a111cab71b58"
OVERSCAN = "7fec09594b8dc7673db339685e2553a48b0ddfce813342f6e74e9cb63463f307"
SHAPES = ("1x8", "8x1", "4x4", "8x8")
METHODS = ("bothHalves", "physicalRaw", "firstHalf", "secondHalf")
BASE_XY = 128
CELL = 256
CELLS_PER_AXIS = 11
SECTORS_PER_AXIS = 3

def load(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name}: pin differs")
    return json.loads(raw)

def quantile(values, q):
    ordered = sorted(values)
    i = (len(ordered) - 1) * q
    lo = math.floor(i)
    hi = math.ceil(i)
    return ordered[lo] + (i-lo)*(ordered[hi]-ordered[lo])

def build(aperture, overscan):
    rows = []
    notices = Counter()
    for previous, report in zip(aperture["pairs"], overscan["pairs"], strict=True):
        if previous["pairRefs"] != report["pairRefs"]:
            raise ValueError("Mismatched night roster")
        night = report["pairRefs"][0][:8]
        if report["pairRefs"][1][:8] != night:
            raise ValueError("Pair crosses midnight")
        for a, b in zip(previous["trials"], report["trials"], strict=True):
            if (a["x"], a["y"]) != (b["x"], b["y"]):
                raise ValueError("Mismatched detector cell")
            tile = tuple((b[k] - BASE_XY)//CELL for k in ("x", "y"))
            if any(not 0 <= t < CELLS_PER_AXIS for t in tile):
                raise ValueError("Detector cell outside study")
            sector = tuple(t*SECTORS_PER_AXIS//CELLS_PER_AXIS for t in tile)
            for shape in SHAPES:
                old, new = (c["apertures"][shape] for c in (a, b))
                if old["state"] != new["state"]:
                    raise ValueError("Mismatched aperture support status")
                if old["state"] != "MEASURED":
                    notices[(night, shape, old["state"])] += 1
                    continue
                ratios = new["ratioByCorrection"]
                if abs(old["varianceRatio"] - ratios["bothHalves"]) > 1e-12:
                    raise ValueError("Changed baseline ratio")
                if set(ratios) != set(METHODS) or min(ratios.values()) <= 0:
                    raise ValueError("Invalid overscan correction records")
                for correction, ratio in ratios.items():
                    rows.append({"night": night, "sector": sector, "tile": tile, "shape": shape,
                                 "correction": correction, "observedRatio": ratio})
    return rows, {"/".join(key): value for key, value in sorted(notices.items())}

def metrics(predictions, name):
    logs = [math.log(row[name]/row["observedRatio"]) for row in predictions]
    return {"medianSignedLogError": statistics.median(logs),
            "medianAbsoluteLogError": statistics.median(map(abs, logs)),
            "p90AbsoluteLogError": quantile(list(map(abs, logs)), .90)}

def qualify(rows, shape, correction):
    selected = [r for r in rows if r["shape"] == shape and r["correction"] == correction]
    nights = sorted({r["night"] for r in selected})
    if len(nights) != 3:
        raise ValueError("Independent night count differs")
    predictions = []
    for night in nights:
        test = [r for r in selected if r["night"] == night]
        training = [r for r in selected if r["night"] != night]
        # Give each donor night equal influence regardless of the count of valid tiles.
        def fit(candidates):
            groups = [[r["observedRatio"] for r in candidates if r["night"] == other]
                      for other in nights if other != night]
            if any(len(group) < 20 for group in groups):
                raise ValueError("Not enough disjoint donor cells")
            return statistics.median(statistics.median(group) for group in groups)
        all_donors = fit(training)
        for row in test:
            distinct = [r for r in training if r["sector"] != row["sector"]]
            predictions.append({**row, "white": 1.0, "nightHeldOut": all_donors,
                                "nightAndSectorHeldOut": fit(distinct),
                                "doubleHoldoutTrainingCells": len(distinct)})
    scores = {}
    for night in nights:
        tests = [r for r in predictions if r["night"] == night]
        scores[night] = {"cells": len(tests), **{
            predictor: metrics(tests, predictor)
            for predictor in ("white", "nightHeldOut", "nightAndSectorHeldOut")}}
    return {"scoresByNight": scores, "predictions": predictions}

aperture, overscan, out = map(Path, sys.argv[1:])
a = load(aperture, APERTURE)
b = load(overscan, OVERSCAN)
if b["pins"]["apertureReport"] != APERTURE:
    raise ValueError("Reports lack common lineage")
rows, skipped = build(a, b)
report = {"schema": "BKL046_ZTF_RAW_APERTURE_NIGHT_SECTOR_TRANSFER_V1",
          "pins": {"aperture": APERTURE, "overscan": OVERSCAN},
          "samePixelsForComparedVarianceEstimates": True,
          "fieldInstrumentAndFilterShared": True, "sectorsPerAxis": SECTORS_PER_AXIS,
          "sameNightAndSectorExcludedFromDoubleHoldout": True,
          "cases": {shape:{method:qualify(rows, shape, method) for method in METHODS} for shape in SHAPES},
          "retainedFailures": skipped, "nativeExecutions": 0, "scientificClosures": 0}
with out.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
