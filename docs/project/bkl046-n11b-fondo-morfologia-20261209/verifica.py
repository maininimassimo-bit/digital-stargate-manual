"""Use nominal-area ACS differences for spectral and DeMCELS spatial checks."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io.fits import getheader, open as fits_open
from astropy import units as u
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.stats import spearmanr


DISK = Path("O:/")
DEMCELS = Path("U:/coordinatore-r4-bkl046/BKL046-N11-DeMCELS-trasferimento-20261203")
PINS = {
    ("T11", "ha_sub_r"): "ac8a5722b52f6c548cdf1d43456ce0ab206a4a98598d6e48042fbddfcbb770ed",
    ("T12", "ha_sub_r"): "48de9b39f5deb1f3704ad22fd81c68cb3d6d5dcbdc28b5be7d1f6ac27b957511",
    ("T11", "N662.t030"): "d98f0e7f694e139e64ccecd263e11c2bd008359b9bc68c1f0da6bc2436b929a0",
    ("T12", "N662.t030"): "e2996298ec02690b49946ff31c686b8b57af2efb05a09c5377e74ccf425295ad",
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def color_test(rows, spectrum):
    line_high = spectrum["sampledLineMixtureRange"][1]
    continuum_high = spectrum["sampledContinuumRange"][1]
    doublet_high = spectrum["sampledPureDoubletRange"][1]
    blue, red = np.array([[row["correctedDelta"][band] for band in ("f658n", "f660n")]
                          for row in rows]).T
    if np.any(red <= 0):
        raise ValueError("Nonpositive corrected F660N difference in the test support")

    def bound(limit):
        deficit = red / limit - blue
        positive = blue > 0
        return {
            "maximumModelRatio": limit,
            "compatibleApertures": int((deficit <= 0).sum()),
            "minimumRequiredMinusObservedF658n": float(deficit.min()),
            "positiveDeltaRatioMinimum": float((red[positive] / blue[positive]).min()),
        }

    return {"f658nPositive": int((blue > 0).sum()), "f658nNonpositive": int((blue <= 0).sum()),
            "f660nPositive": len(rows), "wifesMixtureAndContinuum": bound(max(line_high, continuum_high)),
            "includingPureDoublet": bound(max(line_high, continuum_high, doublet_high))}


def sample(path, coordinates, blur):
    with fits_open(path, memmap=True) as hdus:
        image = np.array(hdus[0].data, dtype=float)
        if not str(hdus[0].header["FILTER"]).startswith("N662 "):
            raise ValueError(f"Unexpected DECam filter: {path.name}")
        wcs = WCS(hdus[0].header).celestial
    x, y = wcs.world_to_pixel(coordinates)
    if blur:
        scale = np.mean(proj_plane_pixel_scales(wcs)) * 3600
        image = gaussian_filter(image, blur/(2.354820045*scale), mode="constant", cval=np.nan)
    measurements = map_coordinates(image, [y, x], order=1, mode="constant", cval=np.nan)
    if not np.isfinite(measurements).all():
        raise ValueError(f"Incomplete common sampling: {path.name}")
    return measurements.mean(axis=1)


def compare(design, quadrant, response, signal):
    records = []
    for model, predictors in (("plane", design), ("planeAndDeMCELS", np.column_stack((design, signal)))):
        def residual(train, test):
            values, _, rank, _ = np.linalg.lstsq(predictors[train], response[train], rcond=None)
            if rank != predictors.shape[1]:
                raise ValueError("Design lacks column rank")
            return response[test] - predictors[test] @ values, values

        folds = []
        for held in range(4):
            test = np.flatnonzero(quadrant == held)
            train = np.flatnonzero(quadrant != held)
            error, _ = residual(train, test)
            folds.append(float(np.sqrt(np.mean(error**2))))
        center_error, coeff = residual(np.arange(87), [87])
        records.append({"model": model, "heldQuadrantRms": folds, "centerResidual": float(center_error[0]),
                        "meanHeldQuadrantRms": float(np.mean(folds)), "allGridCoefficients": coeff.tolist()})
    return records


def main(output):
    root = Path(__file__).resolve().parent
    protocol = "601c167e27245ddb803c16872fd3f8465bb09927d2de6986d2fee5ada7482352"
    pinned(root / "PROTOCOLLO.md", protocol)
    corrected = pinned(DISK / "BKL046-N11B-FLC-PAM-diffuso-stelle-20261203/riscontro-diffuso.json",
                       "0a1812666ca376f36be1fe105951ee7451357cdc6df27ec91a100b6c39214254")
    all_rows = json.loads(corrected)["grid"]
    grid = [row for row in all_rows if not row["isMainScienceCenter"]]
    center, = [row for row in all_rows if row["isMainScienceCenter"]]
    rows = [*grid, center]
    offsets = np.array([row["coordinates"] for row in rows])
    if len(grid) != 87 or len(np.unique(offsets, axis=0)) != 88:
        raise ValueError("Frozen grid differs")
    roster = root.parent / "BKL046-N11B-WiFeS-Passabande-20261209/riscontro.json"
    spectrum = json.loads(pinned(roster, "e0a40d5439fd99afcf0bd51a42513c5ecf4b1ab6b83a6628fac49b8874b5f212"))
    color = color_test(grid, spectrum)
    fiber_path = DISK / "BKL046-N11B-spettroscopia-riferimento-20261203/t30-giraffe.fits"
    pinned(fiber_path, "859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4")
    header = getheader(fiber_path, 0)
    fiber = SkyCoord(header["RA"], header["DEC"], unit="deg")
    radius = float(getheader(fiber_path, 1)["APERTURE"] * 1800)
    dy, dx = np.mgrid[-13:14, -13:14] * 0.05
    use = np.hypot(dx, dy) <= radius
    coordinates = fiber.spherical_offsets_by((offsets[:, 0, None] + dx[use])*u.arcsec,
                                              (offsets[:, 1, None] + dy[use])*u.arcsec)
    delta = np.array([row["correctedDelta"]["f660n"] for row in rows])
    scale = np.median([row["correctedMean"]["f660n"]["01"] for row in grid])
    quadrant = 2*(offsets[:87, 0] >= 0) + (offsets[:87, 1] >= 0)
    design = np.column_stack((np.ones(len(offsets)), offsets/6))
    scans = []
    for blur in (0, 1):
        for kind in ("ha_sub_r", "N662.t030"):
            vectors = {}
            for tile in ("T11", "T12"):
                path = DEMCELS / f"N11B-LMC_c01_{tile}-{kind}.fits"
                pinned(path, PINS[tile, kind])
                vectors[tile] = sample(path, coordinates, blur)
            checks = {}
            for tile, signal in vectors.items():
                standardized = (signal - np.mean(signal[:87])) / np.std(signal[:87])
                checks[tile] = {"spearmanWithCorrectedF660nDifference": float(spearmanr(signal[:87], delta[:87]).statistic),
                                "models": compare(design, quadrant, delta/scale, standardized)}
            scans.append({"product": kind, "extraBlurFwhmArcsec": blur, "tiles": checks,
                          "spearmanBetweenOverlappingTiles": float(spearmanr(*(row[:87] for row in vectors.values())).statistic)})
    result = {"protocol": "BKL046_N11B_AREA_CORRECTED_BACKGROUND_MULTIBAND_MORPHOLOGY_V1",
              "protocolSha256": protocol, "apertures": len(grid), "apertureRadiusArcsec": radius,
              "areaCorrectedColorTest": color, "morphologyTests": scans,
              "deMcelsExposureIndependenceEstablished": False,
              "absoluteFluxCalibratedAcrossInstruments": False,
              "nativeExecutions": 0, "scientificClosure": False, "backgroundOriginEstablished": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
