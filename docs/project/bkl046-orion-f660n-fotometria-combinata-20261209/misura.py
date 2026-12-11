"""Compare visit ratios using only common sky samples with clean alternatives."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-Orion-F660N-Controllo-CCD-20261209"
DQ = ROOT.parent / "BKL046-Orion-F660N-DQ-20261209" / "riscontro.json"
PINS = {
    ROOT / "PROTOCOLLO.md": "c11e9e3e539f2a5495bbbb7104042eb5cabbc8e135454cf0b0ec0fe67e006b47",
    PRIOR / "verifica.py": "4636c0c30f290149439a8d624d7c1d7cd020638fa2bf25092a79b657870c2dd0",
    PRIOR / "riscontro.json": "043261b0146072498634dd051a89f84f2f4b7ae9d92cdaa2d25047ba2307ec4e",
    DQ: "90879fe4b3fad7e5274273e19197e35acd111a23eaaff1cde5584279efa3da2b",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def stats(values):
    return {"count": int(values.size),
            "p05MedianP95": np.quantile(values, [0.05, 0.5, 0.95]).tolist() if values.size else None}


def average_on(values, support):
    counts = support.sum(axis=-1)
    return np.where(support, values, 0).sum(axis=-1) / counts


def combine(images, weights):
    clean = np.isfinite(images)
    support_weight = np.where(clean, weights, 0).sum(axis=1)
    total = (np.where(clean, images, 0)*weights).sum(axis=1)
    return np.divide(total, support_weight, out=np.full_like(total, np.nan), where=support_weight > 0)


def ratios(means):
    # Group order is F658N 02, F658N 06, F660N 02, F660N 06.
    by_band = np.full((2, means.shape[1]), np.nan)
    np.divide(means[1::2], means[::2], out=by_band,
              where=(means[1::2] > 0) & (means[::2] > 0))
    return by_band, by_band[1]/by_band[0]


def within_group(images, common):
    valid = np.isfinite(images).all(axis=0) & common
    kept = valid.sum(axis=1) >= 30
    short, long = average_on(images[:, kept], valid[kept])
    positive = (short > 0) & (long > 0)
    return {"longOverShort": stats(long[positive]/short[positive]),
            "atLeast30CommonSamples": int(kept.sum()),
            "singleExposureSampleFraction": float((~valid & common).sum()/common.sum()) if common.any() else None}


def report_mode(images, durations, names, sky):
    weights = durations[:, :, None, None]
    equal = combine(images, np.ones_like(weights))
    time = combine(images, weights)
    common = np.isfinite(equal).all(axis=0)
    if not np.array_equal(common, np.isfinite(time).all(axis=0)):
        raise ValueError("Weight schemes differ in support")
    fractions = common.mean(axis=1)
    kept = fractions >= 0.8
    support = common[kept]
    flux = average_on(equal[:, kept], support)
    time_flux = average_on(time[:, kept], support)
    by_band, contrast = ratios(flux)
    time_by_band, time_contrast = ratios(time_flux)
    positive = np.isfinite(contrast) & np.isfinite(time_contrast)
    dx, dy = sky[kept].T
    quadrants = {(east, north): (dx >= 0 if east == "E" else dx < 0) & (dy >= 0 if north == "N" else dy < 0)
                 for east in ("E", "W") for north in ("N", "S")}
    internal = {name: within_group(image[:, kept], support) for name, image in zip(names, images, strict=True)}
    return {
        "retained80Percent": int(kept.sum()), "maxCoverage": float(fractions.max()),
        "apertureIndices": np.flatnonzero(kept).tolist(),
        "commonSampleCounts": support.sum(axis=1).tolist(),
        "equalWeightVisitRatios": {band: stats(values[np.isfinite(values)])
                                  for band, values in zip(("F658N", "F660N"), by_band, strict=True)},
        "durationWeightVisitRatios": {band: stats(values[np.isfinite(values)])
                                     for band, values in zip(("F658N", "F660N"), time_by_band, strict=True)},
        "equalWeightColorContrast": stats(contrast[positive]),
        "durationWeightColorContrast": stats(time_contrast[positive]),
        "durationToEqualColorContrast": stats(time_contrast[positive]/contrast[positive]),
        "equalWeightContrastByQuadrant": {east+north: stats(contrast[positive & region])
                                         for (east, north), region in quadrants.items()},
        "withinGroup": internal,
        "equalWeightGroupMeans": flux.tolist(),
        "durationWeightGroupMeans": time_flux.tolist(),
    }


def main(output, folder):
    for path, expected in PINS.items():
        if digest(path) != expected:
            raise ValueError(f"Pin differs: {path}")
    prior = json.loads((PRIOR / "riscontro.json").read_bytes())
    dq = json.loads(DQ.read_bytes())
    manifest = PRIOR / "acquisizione.json"
    if digest(manifest) != prior["acquisitionSha256"] or dq["sourceReportSha256"] != PINS[PRIOR / "riscontro.json"]:
        raise ValueError("Source evidence differs")
    records = json.loads(manifest.read_bytes())
    if [row["file"] for row in records] != dq["exposureOrder"]:
        raise ValueError("Source exposure order differs")
    tools = runpy.run_path(str(PRIOR / "verifica.py"))
    grid, coords = tools["setup_sky"]()
    geometry = [tools["geometry"](record, coords, folder) for record in records]
    offsets = {tuple(row) for row in prior["geometryOffsetsEastNorthArcsec"]}
    selected = np.array([tuple(row) in offsets for row in grid])
    chips = np.asarray(prior["physicalChip"])
    if selected.sum() != len(chips) or any(np.any(row[0][selected] != chips) for row in geometry):
        raise ValueError("Aperture geometry differs")
    groups = [(band, visit) for band in tools["BANDS"] for visit in tools["VISITS"]]
    indices = [sorted((index for index, row in enumerate(records)
                       if (row["filter"], row["visit"]) == group),
                      key=lambda index: records[index]["exposureSeconds"]) for group in groups]
    duration = np.array([[records[index]["exposureSeconds"] for index in pair] for pair in indices])
    if any(tuple(pair) != tools["BANDS"][band] for (band, _), pair in zip(groups, duration, strict=True)):
        raise ValueError("Exposure pairs differ")
    samples = np.array([tools["science_samples"](row, coords[selected], chips, item[2], folder)
                        for row, item in zip(records, geometry, strict=True)])
    names = [f"{band}-{visit}" for band, visit in groups]
    results = {str(mode): report_mode(samples[:, mode][indices], duration, names, grid[selected])
               for mode in (0, 1)}
    for key in ("retained80Percent", "maxCoverage"):
        if results["0"][key] != dq["alternateExposureCleanCoverage"][key]:
            raise ValueError("Alternate clean coverage differs from the independent diagnostic")
    report = {"groupOrder": names, "durationsSeconds": duration.tolist(), "reportByExtraBlurArcsec": results,
              "geometryQualifiedApertures": len(chips), "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"],
              "sourceReportSha256": PINS[PRIOR / "riscontro.json"], "dqDiagnosticSha256": PINS[DQ],
              "localPassbandCalibrated": False, "scientificClosure": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
