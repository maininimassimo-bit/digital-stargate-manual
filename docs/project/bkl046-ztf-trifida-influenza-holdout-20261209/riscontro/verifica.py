"""Measure sensitivity to one omitted held-out star, without refitting."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import numpy as np


SOURCE = "BKL046-MARS-ZTF-M20-Copertura-Filtro-1800-20261209"
WORKSPACE = Path(__file__).resolve().parents[1]
RECIPES = ("unconvolved", "header", "trainingMoments")


def compare(fold):
    rows = fold["test"]
    if len(rows) != fold["commonPhotometricTest"] or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Held-out roster differs")
    if min(len(rows), fold["commonPhotometricTrain"]) < 5:
        raise ValueError("Fold does not meet the frozen minimum")
    metrics = {}
    for name in ("shape", "3", "7"):
        errors = {}
        for index in (0, 2):
            stats = fold["statistics"][RECIPES[index]]
            if name == "shape":
                values = [abs(row["moments"][index]) for row in rows]
                expected = stats["testMomentDifferenceArcsec2"]["p90Abs"]
            else:
                scale = stats["trainFluxScale"][name]
                values = [abs(row["ratios"][index][name] / scale - 1) for row in rows]
                expected = stats["flux"][name]["p90Abs"]
            if not np.all(np.isfinite(values)) or not np.isclose(np.quantile(values, .9), expected,
                                                                 rtol=0, atol=1e-14):
                raise ValueError("Published statistic did not reproduce")
            errors[index] = np.asarray(values)
        base = float(np.quantile(errors[2], .9) - np.quantile(errors[0], .9))
        changes = [float(np.quantile(np.delete(errors[2], i), .9) -
                         np.quantile(np.delete(errors[0], i), .9)) for i in range(len(rows))]
        signs = Counter("favorsConvolution" if d < -1e-14 else "favorsUnconvolved" if d > 1e-14
                        else "equal" for d in changes)
        metrics[name] = {"fullDelta": base, "minOmissionDelta": min(changes),
                         "maxOmissionDelta": max(changes), "signs": dict(signs)}
    return {"trainingGroup": fold["trainingGroup"], "trainingCount": fold["commonPhotometricTrain"],
            "holdoutCount": len(rows), "omissions": len(rows),
            "subsetsMeetMinimum": len(rows) - 1 >= 5, "metrics": metrics}


def main(root):
    source = WORKSPACE / SOURCE
    from hashlib import sha256
    if sha256((source / "verifica.py").read_bytes()).hexdigest() != "7f24bdab1360ec53dcc51982df6ee9e071ff1ac6774420744f72609c0394df47":
        raise ValueError("Directional runner differs")
    module = runpy.run_path(str(source / "verifica.py"))
    archived = json.loads(module["pinned"](source / "riscontro.json",
        "26ec6c5390014fc6f880d97b70b4432da1de569b360bed7542c935b0afa3fc75"))
    folder = root / module["WIDE"]
    engine = folder / "collauda.py"
    module["pinned"](engine, module["WIDE_PIN"])
    old = runpy.run_path(str(engine))
    module["pinned"](module["GUARD"], module["GUARD_PIN"])
    guard = runpy.run_path(str(module["GUARD"]))["guarded_cut"]
    radii = []
    old["main"].__globals__["extended_experiment"] = module["patch"](old["extended_experiment"], guard, radii)
    with TemporaryDirectory(prefix="m20-holdout-") as work:
        result = Path(work) / "measurements.json"
        old["main"](root, folder, result)
        trial = json.loads(result.read_bytes())
    summary = []
    for row, expected, radius in zip(trial["pairs"], archived["pairs"], radii, strict=True):
        pair = row["wideFootprint"]
        folds = pair["comparison"]["folds"]
        if (pair["referenceIds"] != expected["referenceIds"] or
                pair["pairedStars"] != expected["parentPairedStars"] or
                radius != expected["supportRadiusByImage"] or
                module["support"](pair) != expected["directional"] or
                [fold["statistics"] for fold in folds] != expected["statistics"]):
            raise ValueError("Archived directional result differs")
        summary.append({"referenceIds": pair["referenceIds"],
                        "folds": [compare(fold) for fold in folds if fold["statistics"]]})
    return {"schema": "BKL046_ZTF_TRIFID_HELDOUT_STAR_SENSITIVITY_V1", "baselineReproduced": True,
            "pairs": summary, "independentNewExposures": False, "nativeExecutions": 0,
            "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))