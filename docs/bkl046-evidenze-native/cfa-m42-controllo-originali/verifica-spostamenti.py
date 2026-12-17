"""Measure frame translations without resampling the Bayer mosaic."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import os
import sys

root, decoder, dependencies, vc = map(Path, sys.argv[1:])
manifest = (root / "acquisizione.json").read_bytes()
raw_receipt = json.loads((root / "riscontro-raw.json").read_bytes())
if sha256(manifest).hexdigest() != raw_receipt["manifestSha256"]:
    raise ValueError("Manifest differs from decoded originals")
rows = [x for x in json.loads(manifest)["originals"] if x["member"].split("/")[-2] == "lights"]
rows.sort(key=lambda x: (x["originalLocalTime"], x["name"]))
if len(rows) != 16:
    raise ValueError("Expected 16 chronological light frames")
packages = decoder / "rawpy-wheel"
handles = [os.add_dll_directory(str(d)) for d in (packages / "rawpy", vc)]
sys.path[:0] = [str(packages), str(dependencies)]
import numpy as np
import rawpy

size = 384
tiles = [(210, 400), (210, 1180), (740, 400), (740, 1180)]
window = np.outer(np.hanning(size), np.hanning(size))
max_shift = 48


def spectra(row):
    path = root / row["name"]
    if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError(f"Original differs: {row['name']}")
    out = []
    with rawpy.imread(str(path)) as raw:
        visible = raw.raw_image_visible
        for y, x in tiles:
            patch = visible[2*y:2*(y+size), 2*x:2*(x+size)]
            green = (patch[0::2, 1::2].astype(float) + patch[1::2, 0::2]) * 0.5
            limits = np.percentile(green, [5, 99.5])
            green = np.clip(green, *limits)
            out.append(np.fft.rfft2((green - np.median(green)) * window))
    return out


def shift(reference, frame):
    cross = frame * np.conj(reference)
    scale = np.abs(cross)
    cross /= np.maximum(scale, scale.max()*1e-10)
    corr = np.fft.fftshift(np.fft.irfft2(cross, s=(size, size)))
    mid = size // 2
    region = corr[mid-max_shift:mid+max_shift+1, mid-max_shift:mid+max_shift+1]
    y, x = np.unravel_index(np.argmax(region), region.shape)
    peak = float(region[y, x])
    mask = np.ones(region.shape, dtype=bool)
    mask[max(y-2, 0):y+3, max(x-2, 0):x+3] = False
    second = float(region[mask].max())
    return {
        "dySensorPixels": int(2 * (y - max_shift)),
        "dxSensorPixels": int(2 * (x - max_shift)),
        "peakRatio": peak / max(second, 1e-10),
        "interior": bool(0 < y < region.shape[0]-1 and 0 < x < region.shape[1]-1),
    }


rng = np.random.default_rng(42)
test = rng.normal(size=(size, size))
if [shift(np.fft.rfft2(test), np.fft.rfft2(np.roll(test, (7, -13), axis=(0, 1))))[key]
    for key in ("dySensorPixels", "dxSensorPixels")] != [14, -26]:
    raise ValueError("Translation direction control failed")
reference = spectra(rows[0])
results = []
for row in rows:
    estimates = [shift(a,b) for a,b in zip(reference, spectra(row))]
    accepted = [item for item in estimates if item["interior"] and item["peakRatio"] >= 1.5]
    ys = [item["dySensorPixels"] for item in accepted]
    xs = [item["dxSensorPixels"] for item in accepted]
    consensus = len(accepted) >= 3 and max(ys)-min(ys) <= 2 and max(xs)-min(xs) <= 2
    results.append({
        "name": row["name"], "originalLocalTime": row["originalLocalTime"],
        "estimates": estimates,
        "dySensorPixels": median(ys) if consensus else None,
        "dxSensorPixels": median(xs) if consensus else None,
    })

report = {
    "schema": "BKL046_M42_THIRD_CFA_FIELD_TRANSLATION_V1",
    "manifestSha256": raw_receipt["manifestSha256"],
    "reference": rows[0]["name"],
    "tilesGreenCoordinatesYX": tiles,
    "tileSideGreen": size,
    "maxShiftSensorPixels": 2 * max_shift,
    "minimumPeakRatio": 1.5,
    "minimumAgreeingTiles": 3,
    "maximumSpreadSensorPixels": 2,
    "gridStepSensorPixels": 2,
    "directionControlPassed": True,
    "results": results,
}
path = root / "riscontro-spostamenti.json"
with path.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True), file=out)
print(json.dumps([[r["name"], r["dySensorPixels"], r["dxSensorPixels"]] for r in results]))