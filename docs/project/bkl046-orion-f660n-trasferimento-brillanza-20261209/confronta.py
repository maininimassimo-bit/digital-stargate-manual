"""Compare affine transfer models on held-out regions of common ACS support."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
PINNED = {
    "protocol": (ROOT / "PROTOCOLLO.md", "e5abc70cf52d8b235592bcb4ee1fa7ce624ac7788a446083f257e5437cd067ea"),
    "geometry": (ROOT.parent / "BKL046-Orion-F660N-Controllo-CCD-20261209/riscontro.json",
                 "043261b0146072498634dd051a89f84f2f4b7ae9d92cdaa2d25047ba2307ec4e"),
    "photometry": (ROOT.parent / "BKL046-Orion-F660N-Fotometria-Combinata-20261209/riscontro.json",
                   "11d471d1dd87dcff31f456213069af4969786eb23b351adededf84aff0a0e797"),
}


def verify_inputs():
    contents = {}
    for role, (path, expected) in PINNED.items():
        payload = path.read_bytes()
        if sha256(payload).hexdigest() != expected:
            raise ValueError(f"{role} source differs")
        if path.suffix == ".json":
            contents[role] = json.loads(payload)
    return contents["geometry"], contents["photometry"]


def split(sky):
    centered = sky - np.median(sky, axis=0)
    east, north = (centered >= 0).T
    folds = {"eastNorth": east & north, "eastSouth": east & ~north,
             "westNorth": ~east & north, "westSouth": ~east & ~north}
    if any(hold.sum() < 30 for hold in folds.values()):
        raise ValueError("Fewer than 30 held-out apertures in a spatial block")
    return centered/centered.std(axis=0), folds


def predict(models, train, hold):
    predictions = {}
    for name, (baseline, design, response) in models.items():
        if design is None:
            predictions[name] = baseline[hold]
            continue
        coefficients, _, rank, _ = np.linalg.lstsq(design[train], response[train], rcond=None)
        if rank != design.shape[1]:
            raise ValueError(f"Rank-deficient design: {name}")
        predictions[name] = baseline[hold] + design[hold] @ coefficients
    return predictions


def transfer(before, after, coords, folds):
    scale = np.median(before)
    x, y = before/scale, after/scale
    ones = np.ones_like(x)
    zero = np.zeros_like(x)
    plane = np.column_stack((ones, coords))
    models = {
        "identity": (x, None, y),
        "constantOffset": (x, ones[:, None], y-x),
        "constantGain": (zero, x[:, None], y),
        "affine": (zero, np.column_stack((ones, x)), y),
        "spatialOffset": (x, plane, y-x),
        "spatialGain": (zero, plane*x[:, None], y),
    }
    results = {}
    for block, hold in folds.items():
        predictions = predict(models, ~hold, hold)
        observed = y[hold]
        norm = np.median(observed)
        results[block] = {name: float(np.sqrt(np.mean((estimated-observed)**2))/norm)
                          for name, estimated in predictions.items()}
    return {"rmsOverHeldMedianByBlock": results,
            "improvementsOverIdentity": {model: sum(row[model] < row["identity"] for row in results.values())
                                         for model in models if model != "identity"},
            "lowestMeanRms": min(models, key=lambda model: np.mean([row[model] for row in results.values()]))}


def compare(mode, means_name, offsets, displacement):
    idx = np.array(mode["apertureIndices"])
    means = np.asarray(mode[means_name])
    positive = np.isfinite(means).all(axis=0) & (means > 0).all(axis=0)
    retained = idx[positive]
    means = means[:, positive]
    coords, folds = split(offsets[retained])
    shift = displacement[retained]
    bands = {band: transfer(before, after, coords, folds)
             for band, before, after in zip(("F658N", "F660N"), means[::2], means[1::2], strict=True)}
    return {"commonPositiveApertures": int(positive.sum()),
            "aperturesByHeldBlock": {name: int(mask.sum()) for name, mask in folds.items()},
            "ccdXShiftPixelRange": [float(shift.min()), float(shift.max())],
            "pearsonShiftVsEastNorth": np.corrcoef(shift, coords, rowvar=False)[0, 1:].tolist(),
            "bands": bands}


def main(output):
    geometry, photometry = verify_inputs()
    if photometry["groupOrder"] != ["F658N-02", "F658N-06", "F660N-02", "F660N-06"]:
        raise ValueError("Photometry group order differs")
    if photometry["sourceReportSha256"] != PINNED["geometry"][1]:
        raise ValueError("Photometry and geometry refer to different inputs")
    offsets = np.asarray(geometry["geometryOffsetsEastNorthArcsec"])
    displacement = np.asarray(geometry["xDisplacementPx"])
    modes = photometry["reportByExtraBlurArcsec"]
    results = {f"{blur}arcsec-{weight}": compare(modes[str(blur)], f"{weight}WeightGroupMeans", offsets, displacement)
               for blur in (0, 1) for weight in ("equal", "duration")}
    report = {"sourceSha256": {role: item[1] for role, item in PINNED.items()},
              "primaryMode": "1arcsec-equal", "reports": results,
              "scientificClosure": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
