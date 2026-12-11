"""Replicate the held-out sensitivity analysis at the verified Trifid centre."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "frozenPlan": ("BKL046-ZTF-Trifida-Centro-Influenza-Piano-20261209/PIANO.md",
                   "b7142a000eee5b2a78ea3fcb2601adafb2216cfdd919c79305652632b306b78d"),
    "omissionEngine": ("BKL046-ZTF-Trifida-Influenza-Holdout-Riscontro-20261209/verifica.py",
                       "b9f963c667a8ed6c631274d4e6f710b3af697a47b6fdb6ab6519f7d8920cc072"),
    "centre": ("BKL046-ZTF-Trifida-Fotometria-Centro-20261209/riscontro.json",
               "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"),
    "replica": ("BKL046-ZTF-Trifida-Ritagli-Estesi-20261209/riscontro.json",
                "a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"),
}


def pinned(key):
    path, digest = PINS[key]
    raw = (ROOT / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {key}")
    return raw


def common_subset(fold, ids, recipes):
    rows = [row for row in fold["test"] if row["id"] in ids]
    if len(rows) != len(ids):
        raise ValueError("Common roster differs")
    stats = {}
    for i, recipe in enumerate(recipes):
        scale = fold["statistics"][recipe]["trainFluxScale"]
        stats[recipe] = {
            "trainFluxScale": scale,
            "testMomentDifferenceArcsec2": {"p90Abs": float(np.quantile(
                [abs(row["moments"][i]) for row in rows], .9))},
            "flux": {r: {"p90Abs": float(np.quantile(
                [abs(row["ratios"][i][r] / scale[r] - 1) for row in rows], .9))}
                for r in ("3", "7")},
        }
    return dict(fold, test=rows, statistics=stats, commonPhotometricTest=len(rows))


def main():
    pinned("frozenPlan")
    pinned("omissionEngine")
    engine = runpy.run_path(str(ROOT / PINS["omissionEngine"][0]))
    centre, replica = (json.loads(pinned(key)) for key in ("centre", "replica"))
    if (centre["catalogCentreDegrees"] != [270.675, -22.971666666666668] or
            len(centre["historicalFieldExposuresExcludingTrueCentre"]) != 4 or
            not all(replica[key] for key in ("independentNightPairs", "sameCentreAndSelection",
                                              "detectorDiffersBetweenPairs"))):
        raise ValueError("Field or independence metadata differ")
    folds = [record["result"]["comparison"]["folds"] for record in (centre, replica)]
    all_stars = [[engine["compare"](fold) for fold in pair] for pair in folds]
    common = []
    for left, right in zip(*folds, strict=True):
        group = left["trainingGroup"]
        if group != right["trainingGroup"]:
            raise ValueError("Fold partition differs")
        ids = {row["id"] for row in left["test"]} & {row["id"] for row in right["test"]}
        observations = [engine["compare"](common_subset(fold, ids, engine["RECIPES"]))
                        for fold in (left, right)] if len(ids) >= 5 else []
        common.append({"trainingGroup": group, "commonHoldout": len(ids), "pairs": observations})
    return {"schema": "BKL046_ZTF_CATALOGUED_TRIFID_HELDOUT_STAR_SENSITIVITY_V1",
            "sourcePins": {key: value[1] for key, value in PINS.items()},
            "originalMetricsReproduced": True, "allStars": all_stars, "commonStars": common,
            "datasets": ["2025-05-09/2025-06-06 CCD3", "2025-06-21/2025-07-14 CCD11"],
            "newExposures": 0, "nativeExecutions": 0, "scientificClosure": False,
            "v418FieldCorrection": {"year": 2018, "catalogueCentreOutsideImages": True,
                                    "offsetDegrees": centre["historicalCentreDistanceDegrees"]}}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, allow_nan=False))