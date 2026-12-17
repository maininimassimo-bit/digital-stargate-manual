"""Transfer a sky morphology term across disjoint HST exposure pairs."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
DISK = Path("O:/")
BANDS = ("f658n", "f660n")
DURATIONS = (348, 465)
VISITS = ("01", "02")
PROTOCOL_PIN = "7bcadbafe26e358b32f8eadd7e1aedf0931a97279e745c3b7d02c1340c662c45"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def pair_data():
    source = json.loads(pinned(DISK / "BKL046-N11B-F660N-scala-spaziale-20261203/riscontro.json",
                               "06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf"))
    corrected = json.loads(pinned(DISK / "BKL046-N11B-FLC-PAM-diffuso-stelle-20261203/riscontro-diffuso.json",
                                  "0a1812666ca376f36be1fe105951ee7451357cdc6df27ec91a100b6c39214254"))
    metadata = source["exposures"]
    filenames = {(row["filter"], row["visit"], row["exposureSeconds"]): name for name, row in metadata.items()}
    if len(metadata) != 8 or set(filenames) != {(band, visit, t) for band in BANDS for visit in VISITS for t in DURATIONS}:
        raise ValueError("Exposure-pair roster differs")
    rows = {tuple(row["offsetEastNorthArcsec"]): row["data"]["perExposure"]
            for row in source["rows"] if row["data"] is not None}
    grid = [row for row in corrected["grid"] if not row["isMainScienceCenter"]]
    center, = [row for row in corrected["grid"] if row["isMainScienceCenter"]]
    output_rows = [*grid, center]
    offsets = [tuple(row["coordinates"]) for row in output_rows]
    if len(rows) != 88 or len(grid) != 87 or set(rows) != set(offsets):
        raise ValueError("Aperture roster differs")
    area = corrected["diffuseUsesNominalPixelArea"]
    bands = {}
    for band in BANDS:
        pairs = {}
        for duration in DURATIONS:
            names = [filenames[band, visit, duration] for visit in VISITS]
            corrections = np.array([metadata[name]["detectorAreaArcsec2"] / area for name in names])
            pairs[duration] = np.array([[rows[xy][name] for name in names] for xy in offsets]) * corrections
        expected = [[row["correctedMean"][band][visit] for visit in VISITS] for row in output_rows]
        np.testing.assert_allclose((pairs[348] + pairs[465])/2, expected, rtol=1e-13, atol=0)
        bands[band] = pairs
    return np.array(offsets), bands, filenames


def templates(offsets):
    from astropy.coordinates import SkyCoord
    from astropy.io.fits import getheader
    from astropy import units as u

    parent = ROOT.parent / "BKL046-N11B-Fondo-Morfologia-20261209/verifica.py"
    pinned(parent, "1dbbbca89e47f2eb5fbf88885d27b3aac278f5366f499c9e25f9c020c2517f67")
    tool = runpy.run_path(str(parent))
    fiber_path = DISK / "BKL046-N11B-spettroscopia-riferimento-20261203/t30-giraffe.fits"
    pinned(fiber_path, "859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4")
    header = getheader(fiber_path, 0)
    fiber = SkyCoord(header["RA"], header["DEC"], unit="deg")
    radius = getheader(fiber_path, 1)["APERTURE"] * 1800
    dy, dx = np.mgrid[-13:14, -13:14] * 0.05
    mask = np.hypot(dx, dy) <= radius
    angles = np.arange(8) * (np.pi / 4)
    shifts = np.concatenate((np.zeros((1, 2)), *(r * np.column_stack((np.cos(angles), np.sin(angles)))
                                                 for r in (2, 4))))
    centers = (offsets[None, :, :] + shifts[:, None, :]).reshape(-1, 2)
    point = fiber.spherical_offsets_by((centers[:, 0, None] + dx[mask])*u.arcsec,
                                       (centers[:, 1, None] + dy[mask])*u.arcsec)
    maps = {}
    kind = "ha_sub_r"
    for tile in ("T11", "T12"):
        path = tool["DEMCELS"] / f"N11B-LMC_c01_{tile}-{kind}.fits"
        pinned(path, tool["PINS"][tile, kind])
        for blur in (0, 1):
            signal = tool["sample"](path, point, blur).reshape(len(shifts), len(offsets))
            maps[tile, blur] = signal
    return shifts, maps


def transfer(before, after, quadrant, plane, signal=None):
    norm = float(np.median(before[:87, 0]))

    def error(train, test):
        if plane is None:
            gain = before[train, 0] @ before[train, 1] / (before[train, 0] @ before[train, 0])
            return (after[test, 1] - gain * after[test, 0]) / norm, float(gain)
        design = plane
        if signal is not None:
            standardized = (signal - np.mean(signal[train])) / np.std(signal[train])
            design = np.column_stack((design, standardized))
        observed = (before[train, 1] - before[train, 0]) / norm
        coeff, _, rank, _ = np.linalg.lstsq(design[train], observed, rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Model design is rank deficient")
        return (after[test, 1] - after[test, 0]) / norm - design[test] @ coeff, coeff.tolist()

    folds = []
    for q in range(4):
        omitted = quadrant == q
        delta, _ = error(np.flatnonzero(~omitted), np.flatnonzero(omitted))
        folds.append(float(np.sqrt(np.mean(delta**2))))
    external, coeff = error(np.arange(87), [87])
    return {"rmsByHeldQuadrant": folds, "meanRms": float(np.mean(folds)),
            "centerResidual": float(external[0]), "trainingGridCoefficients": coeff}


def main(output):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_PIN)
    offsets, bands, filenames = pair_data()
    quadrant = 2*(offsets[:87, 0] >= 0) + (offsets[:87, 1] >= 0)
    if np.bincount(quadrant).min() < 8:
        raise ValueError("Insufficient quadrant support")
    plane = np.column_stack((np.ones(len(offsets)), offsets/6))
    shifts, maps = templates(offsets)
    results = []
    for band, pairs in bands.items():
        for training, testing in (DURATIONS, DURATIONS[::-1]):
            before, after = pairs[training], pairs[testing]
            base = transfer(before, after, quadrant, plane)
            scale = transfer(before, after, quadrant, None)
            comparisons = []
            for (tile, blur), signals in maps.items():
                metrics = [transfer(before, after, quadrant, plane, signal) for signal in signals]
                aligned = metrics[0]
                rank = 1 + sum(row["meanRms"] < aligned["meanRms"] for row in metrics[1:])
                improvements = sum(observed < expected for observed, expected in
                                   zip(aligned["rmsByHeldQuadrant"], base["rmsByHeldQuadrant"], strict=True))
                comparisons.append({"tile": tile, "blurFwhmArcsec": blur,
                                    "alignedRmsRankAmong17": rank, "alignedQuadrantsImproved": improvements,
                                    "metricsInShiftOrder": metrics})
            results.append({"band": band, "trainingSeconds": training, "testSeconds": testing,
                            "scale": scale, "plane": base, "comparisons": comparisons})
    result = {"protocol": "BKL046_N11B_MORPHOLOGY_EXPOSURE_TRANSFER_V1", "protocolSha256": PROTOCOL_PIN,
              "gridApertures": 87, "frozenExposures": [{"band": b, "visit": v, "seconds": t, "name": leaf}
                                                      for (b, v, t), leaf in sorted(filenames.items())],
              "shiftsEastNorthArcsec": shifts.tolist(), "transfers": results,
              "sameVisits": True, "spatialControlsAreIndependentObservations": False,
              "scientificClosure": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
