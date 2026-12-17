"""Test whether spatial derivatives of the independent scene predict ACS differences."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io.fits import getheader
from astropy import units as u
import numpy as np


ROOT = Path(__file__).resolve().parent
PROTOCOL_PIN = "ea5475dc86ef36ab7842453954e71daa6ba78cc04bbb06fd97f4711a859927ed"
STEP = 0.5
MODELS = {
    "plane": [],
    "planeIntensity": [0],
    "planeShift": [1, 2],
    "planeBlur": [3],
    "planeShiftBlur": [1, 2, 3],
    "planeAll": [0, 1, 2, 3],
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def load_previous(directory, digest):
    base = ROOT.parent / directory / "verifica.py"
    pinned(base, digest)
    return runpy.run_path(str(base))


def derivative_templates(offsets, tool):
    spectrum = tool["DISK"] / "BKL046-N11B-spettroscopia-riferimento-20261203/t30-giraffe.fits"
    pinned(spectrum, "859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4")
    coord = getheader(spectrum, 0)
    fiber = SkyCoord(coord["RA"], coord["DEC"], unit="deg")
    radius = getheader(spectrum, 1)["APERTURE"] * 1800
    dy, dx = np.mgrid[-13:14, -13:14] * 0.05
    mask = np.hypot(dx, dy) <= radius
    shifts = STEP * np.array([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]])
    centers = (offsets[None, :, :] + shifts[:, None, :]).reshape(-1, 2)
    sky = fiber.spherical_offsets_by((centers[:, 0, None] + dx[mask])*u.arcsec,
                                    (centers[:, 1, None] + dy[mask])*u.arcsec)
    views = {}
    for tile in ("T11", "T12"):
        path = tool["DEMCELS"] / f"N11B-LMC_c01_{tile}-ha_sub_r.fits"
        pinned(path, tool["PINS"][tile, "ha_sub_r"])
        for blur in (0, 1):
            image, east, west, north, south = tool["sample"](path, sky, blur).reshape(len(shifts), len(offsets))
            dx = (east - west) / (2 * STEP)
            dy = (north - south) / (2 * STEP)
            laplacian = (east + west + north + south - 4*image) / STEP**2
            views[tile, blur] = np.column_stack((image, dx, dy, laplacian))
    return views


def transfer(before, after, quadrant, plane, template):
    norm = float(np.median(before[:87, 0]))
    train_delta = (before[:, 1] - before[:, 0]) / norm
    test_delta = (after[:, 1] - after[:, 0]) / norm
    all_grid = np.arange(87)

    def residual(features, train, test):
        mean = features[train].mean(axis=0)
        std = features[train].std(axis=0)
        if np.any(std <= 0):
            raise ValueError("Constant morphology feature")
        design = np.column_stack((plane, (features - mean) / std))
        coefficients, _, rank, _ = np.linalg.lstsq(design[train], train_delta[train], rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Model loses rank")
        return test_delta[test] - design[test] @ coefficients, coefficients.tolist()

    records = {}
    for model, cols in MODELS.items():
        features = template[:, cols]
        folds = []
        for q in range(4):
            test = quadrant == q
            errors, _ = residual(features, all_grid[~test], all_grid[test])
            folds.append(float(np.sqrt(np.mean(errors**2))))
        center, terms = residual(features, all_grid, [87])
        records[model] = {"rmsByHeldQuadrant": folds, "meanRms": float(np.mean(folds)),
                          "centerResidual": float(center[0]), "trainingGridCoefficients": terms}
    return records


def main(output):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_PIN)
    pairs = load_previous("BKL046-N11B-Morfologia-Transfer-20261209",
                          "de6be08973a80cb8636d5860016d331b9bf4b378b68e274e1bf22db92d29eb89")
    samples = load_previous("BKL046-N11B-Fondo-Morfologia-20261209",
                            "1dbbbca89e47f2eb5fbf88885d27b3aac278f5366f499c9e25f9c020c2517f67")
    offsets, bands, _ = pairs["pair_data"]()
    quad = 2*(offsets[:87, 0] >= 0) + (offsets[:87, 1] >= 0)
    plane = np.column_stack((np.ones(len(offsets)), offsets/6))
    views = derivative_templates(offsets, samples)
    checks = [{"band": band, "trainingSeconds": a, "testingSeconds": b,
               "tile": tile, "extraBlurFwhmArcsec": blur,
               "models": transfer(exposures[a], exposures[b], quad, plane, template)}
              for band, exposures in bands.items() for a, b in ((348, 465), (465, 348))
              for (tile, blur), template in views.items()]
    result = {"protocol": "BKL046_N11B_MORPHOLOGY_INTENSITY_SHIFT_BLUR_V1",
              "protocolSha256": PROTOCOL_PIN, "differenceStepArcsec": STEP,
              "gridApertures": 87, "checks": checks, "newIndependentVisits": 0,
              "physicalAttribution": False, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
