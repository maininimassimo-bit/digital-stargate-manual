"""Sensitivity of the RGGB two-half comparison to detector-region removal."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PACKAGES = "O:/BKL046-ACS-WFC-runtime-7.2.0"
sys.path.insert(0, PACKAGES)
import numpy as np

def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Changed input {path.name}")
    return json.loads(raw)

def m8_positions(path, report):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != report["archiveSha256"]:
            raise ValueError("Changed M8–M20 input archive")
    with ZipFile(path) as archive:
        raw = archive.read("manifest.json")
        if sha256(raw).hexdigest() != report["indexSha256"]:
            raise ValueError("Changed mosaic index")
        index = json.loads(raw)
        leaf = index["frames"][0]["manifest"]
        raw = archive.read(leaf)
        if sha256(raw).hexdigest() != index["files"][leaf]:
            raise ValueError("Changed frame manifest")
        frame = json.loads(raw)
    if frame["ordinal"] != 1:
        raise ValueError("Unexpected coordinate frame")
    return {row["star"]: np.add(row["cropOriginXY"], row["centerXY"]) for row in frame["stamps"]}

def flux_difference(cell, mode, ic):
    values = cell["modes"][mode]
    first, second = values["fluxByHalf"] if ic else [r["measuredFlux"] for r in values]
    if min(first, second) <= 0:
        raise ValueError("Nonpositive flux in measured support")
    return 200 * abs(first - second) / (first + second)

def effect(pairs):
    p90 = np.percentile(pairs, 90, axis=0)
    return float(p90[1] - p90[0])

def analyze(report, positions, ic):
    rows = {r["ordinal"]: r["results"] for r in report["rows"]} if ic else report["rows"]
    keys = list(rows)
    if not set(keys) <= positions.keys():
        raise ValueError("Missing stellar position")
    xy = np.array([positions[key] for key in keys])
    axes = xy.max(axis=0) - xy.min(axis=0)
    if np.any(axes <= 0):
        raise ValueError("Degenerate detector extent")
    cells = np.minimum(2, np.floor(3 * (xy - xy.min(axis=0)) / axes)).astype(int)
    block = dict(zip(keys, map(tuple, cells), strict=True))
    shared = {key for key, row in rows.items()
              if all(row[cal][ch]["state"] == "MEASURED" for cal in "AB" for ch in "RGB")}
    results = {}
    for cal in "AB":
        results[cal] = {}
        for ch in "RGB":
            measured = [key for key in keys if rows[key][cal][ch]["state"] == "MEASURED"]
            pairs = np.asarray([[flux_difference(rows[key][cal][ch], mode, ic)
                                 for mode in ("directCfa", "debayerFirst")] for key in measured])
            baseline = report["summary"][cal][ch]
            n = "stars" if ic else "measuredStars"
            expected = [baseline[mode]["p90HalfFluxDifferencePercent"] for mode in ("directCfa", "debayerFirst")]
            np.testing.assert_allclose(np.percentile(pairs, 90, axis=0), expected, atol=1e-12, rtol=0)
            if len(pairs) != baseline["directCfa"][n] or len(pairs) != baseline["debayerFirst"][n]:
                raise ValueError("Changed full-cohort denominator")
            occupied = sorted({block[key] for key in measured})
            omissions = []
            for group in occupied:
                keep = np.array([block[key] != group for key in measured])
                if keep.sum() <= 10:
                    raise ValueError("Too few sites after region removal")
                omissions.append({"cellXY": list(map(int, group)), "starsOmitted": int((~keep).sum()),
                                  "p90DeltaPoints": effect(pairs[keep])})
            restricted = pairs[[k in shared for k in measured]]
            results[cal][ch] = {
                "stars": len(measured), "deltaPoints": effect(pairs),
                "commonRgbBothCalibrationsStars": len(restricted),
                "commonRgbBothCalibrationsDeltaPoints": effect(restricted),
                "deltaRangeAcrossCellOmissions": [min(r["p90DeltaPoints"] for r in omissions),
                                                   max(r["p90DeltaPoints"] for r in omissions)],
                "perCellOmission": omissions,
            }
    return results

base, target = map(Path, sys.argv[1:])
pins = {
    "m8m20": "055c428c6f6828679ff924b1dd8b6cc91757399f1d302a99004676796b1040ac",
    "ic1805": "92aa576b08abaedc83bd78f325078e2e40591cc6ec075b3add28c12f09558eb4",
    "ic1805Coordinates": "eb36f255976fbef04ea8dd3acc20201153f20bec4dff1b3fe80c723e8d7768ae",
}
m8, ic, coords = (load(base / name / "riscontro.json", pins[key]) for name, key in (
    ("BKL046-CFA-M8-M20-Debayer-Ordine-Reale-20261207", "m8m20"),
    ("BKL046-CFA-IC1805-Debayer-Ordine-Reale-20261207", "ic1805"),
    ("BKL046-CFA-IC1805-stelle-v1", "ic1805Coordinates")))
if ic["pins"]["stars"] != pins["ic1805Coordinates"]:
    raise ValueError("Unbound IC 1805 positions")
path = base / "BKL046-CFA-M8-M20-input-calibrati-v2" / "BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip"
report = {"schema": "BKL046_RGGB_SPATIAL_SENSITIVITY_V1", "pins": pins,
          "analysis": "Omit one occupied cell from a 3 by 3 grid over the complete cohort detector extent.",
          "m8m20": analyze(m8, m8_positions(path, m8), False),
          "ic1805": analyze(ic, dict(enumerate(coords["referenceCoordinatesBinned"])), True),
          "nativeExecutions": 0, "scientificClosures": 0}
payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
with target.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(payload)
