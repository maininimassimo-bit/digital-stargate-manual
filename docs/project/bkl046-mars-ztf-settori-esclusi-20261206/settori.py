"""Measure detector-sector sensitivity in the pinned paired ZTF photometry."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


SOURCE = "ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054"
RADII = ("3", "7")


def summary(errors):
    return {
        "n": len(errors),
        "median": float(np.median(errors)),
        "p90Abs": float(np.percentile(np.abs(errors), 90)),
        "p95Abs": float(np.percentile(np.abs(errors), 95)),
    }


def compare(rows):
    sectors = sorted({tuple(row["sector"]) for row in rows})
    assert len({row["id"] for row in rows}) == len(rows)
    positions = np.asarray([row["displacementPixel"] for row in rows])
    ratios = np.asarray([[row["rawRatios"][r] for r in RADII] for row in rows])
    assert np.isfinite(positions).all() and np.isfinite(ratios).all() and np.all(ratios > 0)
    registration = np.full(len(rows), np.nan)
    residual = np.full_like(ratios, np.nan)
    folds = []
    for sector in sectors:
        held = np.asarray([tuple(row["sector"]) == sector for row in rows])
        if np.count_nonzero(~held) < 5:
            continue
        shift = np.median(positions[~held], axis=0)
        scale = np.median(ratios[~held], axis=0)
        registration[held] = np.linalg.norm(positions[held] - shift, axis=1)
        residual[held] = ratios[held] / scale - 1
        folds.append({
            "sector": list(sector), "trainingStars": int(np.count_nonzero(~held)),
            "testStars": int(np.count_nonzero(held)), "shiftPixels": shift.tolist(),
            "transferScales": dict(zip(RADII, scale.tolist())),
            "registrationPixels": summary(registration[held]),
            "flux": {r: summary(residual[held, i]) for i, r in enumerate(RADII)},
        })
    usable = np.isfinite(registration)
    assert np.all(usable) and len(folds) == len(sectors)
    assert sum(fold["testStars"] for fold in folds) == len(rows)
    robust = [fold for fold in folds if fold["testStars"] >= 5]
    return {
        "stars": len(rows), "sectors": len(sectors), "sectorsWithFiveTestStars": len(robust),
        "pooled": {
            "registrationPixels": summary(registration),
            "flux": {r: summary(residual[:, i]) for i, r in enumerate(RADII)},
        },
        "worstSupportedSector": {
            "minimumTestStars": 5,
            "registrationP95Pixels": max((f["registrationPixels"]["p95Abs"] for f in robust), default=None),
            "photometryP90Fraction": {
                r: max((f["flux"][r]["p90Abs"] for f in robust), default=None) for r in RADII
            },
        },
        "folds": folds,
    }


def run(source, output):
    raw = source.read_bytes()
    assert sha256(raw).hexdigest() == SOURCE
    evidence = json.loads(raw)
    fields = []
    for field in evidence["fields"]:
        controls = field["controls"]
        assert len(controls) == 3
        assert len({c["controlHeader"]["OBSJD"] for c in controls}) == 3
        common = set.intersection(*[{row["id"] for row in c["rows"]} for c in controls])
        comparisons = []
        for control in controls:
            rows = control["rows"]
            assert len(rows) == control["measured"]
            repeated = [row for row in rows if row["id"] in common]
            comparisons.append({
                "epoch": control["controlHeader"]["FILENAME"],
                "allPaired": compare(rows),
                "commonAcrossThreeEpochs": compare(repeated),
            })
        fields.append({"field": field["field"], "commonStars": len(common), "controls": comparisons})
    report = {
        "schema": "BKL046_ZTF_HELD_OUT_DETECTOR_SECTOR_V1",
        "pairedInputSha256": SOURCE,
        "trainingMinimum": 5,
        "photometricModel": "per-epoch median raw control-to-reference flux ratio outside test sector",
        "registrationModel": "per-epoch median displacement outside test sector",
        "exploratory": True,
        "confidenceIntervalsEstimated": False,
        "scientificAcceptanceThresholdsEstablished": False,
        "nativePixInsightExecution": False,
        "fields": fields,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
