"""Transfer a morphology template from two prior WFPC2 F656N exposures."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parent
DISK = Path("O:/")
WFPC2 = Path("U:/coordinatore-r4-bkl046/BKL046-N11B-WFPC2-pose-separate-20261203")
PINS = {
    "u3me0101r": "44e43206618793fbc920ce374fb4ba79ff2969cddf25ef2cd9caa48148f7c197",
    "u3me0102r": "150d624fb6300dfe900d7b984ba6432280bf06c024c3b9f1d958d822afc06089",
}
PROTOCOL_PIN = "aa6b2ae4a811b083c6c5ccd22041aa2d621e0ada7279857e001a6be249f3e4e8"
EXTENSION_PIN = "007111a3ed2bd41d97fbe464d07acdd5319c427c95d60bd9c17a2fb5385122b2"


def pinned(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")


def sky_grid(offsets):
    path = DISK / "BKL046-N11B-spettroscopia-riferimento-20261203/t30-giraffe.fits"
    pinned(path, "859eed2f05cd5725760cce59b277f366d45023fe5de3d952bd09420d44fac4a4")
    hdr = fits.getheader(path, 0)
    fiber = SkyCoord(hdr["RA"], hdr["DEC"], unit="deg")
    radius = fits.getheader(path, 1)["APERTURE"] * 1800
    dy, dx = np.mgrid[-13:14, -13:14] * 0.05
    inside = np.hypot(dx, dy) <= radius
    return fiber.spherical_offsets_by((offsets[:, 0, None] + dx[inside])*u.arcsec,
                                      (offsets[:, 1, None] + dy[inside])*u.arcsec)


def exposure(root, coords):
    leaf = WFPC2 / f"{root}_flt.fits"
    pinned(leaf, PINS[root])
    with fits.open(leaf, memmap=True, checksum=True) as hdus:
        header = hdus[0].header
        if tuple(header[k] for k in ("PROPOSID", "INSTRUME", "FILTNAM1", "ROOTNAME", "EXPTIME")) != (
                6698, "WFPC2", "F656N", root, 500):
            raise ValueError("Unexpected WFPC2 exposure")
        science = hdus["SCI", 3]
        if science.header["DETECTOR"] != 3 or science.header["BUNIT"] != "COUNTS":
            raise ValueError("Unexpected WF3 extension")
        data = np.array(science.data, dtype=float) / header["EXPTIME"]
        err, dq = (hdus[k, 3].data for k in ("ERR", "DQ"))
        good = np.isfinite(data) & np.isfinite(err) & (err > 0) & (dq == 0)
        wcs = WCS(science.header, hdus).celestial
        px, py = wcs.world_to_pixel(coords)
        finite = np.isfinite(px) & np.isfinite(py)
        ix = np.rint(np.where(finite, px, -1)).astype(int)
        iy = np.rint(np.where(finite, py, -1)).astype(int)
        region = finite & (ix >= 0) & (iy >= 0) & (ix < data.shape[1]) & (iy < data.shape[0])
        px_idx = (iy[region], ix[region])
        scale = np.mean(proj_plane_pixel_scales(wcs)) * 3600
        results = {}
        for blur in (0, 1):
            if blur:
                sigma = blur / (2.354820045 * scale)
                weight = gaussian_filter(good.astype(float), sigma, mode="constant", cval=0)
                summed = gaussian_filter(np.where(good, data, 0), sigma, mode="constant", cval=0)
                image = np.divide(summed, weight, out=np.full_like(summed, np.nan), where=good & (weight >= 0.8))
            else:
                image = np.where(good, data, np.nan)
            sampled = np.full(ix.shape, np.nan)
            sampled[region] = image[px_idx]
            results[root, blur] = sampled
        return results, float(header["EXPSTART"])


def summarize(signal, common):
    return np.divide(np.where(common, signal, 0).sum(axis=1), common.sum(axis=1),
                     out=np.full(len(common), np.nan), where=common.sum(axis=1) > 0)


def transfer(before, after, plane, signal, support, partition):
    grid = support.copy()
    grid[-1] = False
    norm = np.median(before[grid, 0])
    observed = (before[:, 1] - before[:, 0]) / norm
    target = (after[:, 1] - after[:, 0]) / norm

    def residual(training, testing, use_signal):
        predictors = plane
        if use_signal:
            signal_norm = (signal - np.mean(signal[training])) / np.std(signal[training])
            predictors = np.column_stack((plane, signal_norm))
        coeff, _, rank, _ = np.linalg.lstsq(predictors[training], observed[training], rcond=None)
        if rank != predictors.shape[1]:
            raise ValueError("Model loses rank")
        return target[testing] - predictors[testing] @ coeff

    models = {}
    for label, use_signal in (("plane", False), ("planeWFPC2", True)):
        scores = []
        for region in np.unique(partition):
            errors = residual(grid & (partition != region), grid & (partition == region), use_signal)
            scores.append(float(np.sqrt(np.mean(errors**2))))
        center = float(residual(grid, [-1], use_signal)[0]) if support[-1] else None
        models[label] = {"rmsByHeldRegion": scores, "meanRms": float(np.mean(scores)), "centerResidual": center}
    return models


def main(output):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_PIN)
    pinned(ROOT / "ESTENSIONE.md", EXTENSION_PIN)
    earlier = ROOT.parent / "BKL046-N11B-Morfologia-Transfer-20261209/verifica.py"
    pinned(earlier, "de6be08973a80cb8636d5860016d331b9bf4b378b68e274e1bf22db92d29eb89")
    offsets, bands, _ = runpy.run_path(str(earlier))["pair_data"]()
    sky = sky_grid(offsets)
    samples, times = {}, {}
    for root in PINS:
        readings, times[root] = exposure(root, sky)
        samples.update(readings)
    common = np.logical_and.reduce([np.isfinite(row) for row in samples.values()])
    coverage = common.mean(axis=1)
    support = coverage >= 0.8
    quadrant = 2*(offsets[:, 0] >= 0) + (offsets[:, 1] >= 0)
    quadrant_counts = np.bincount(quadrant[:-1][support[:-1]], minlength=4)
    profiles = {key: summarize(row, common) for key, row in samples.items()}
    plane = np.column_stack((np.ones(len(offsets)), offsets/6))
    checks = []
    cross = {}
    partitions = {"quadrants": quadrant, "westEast": (offsets[:, 0] >= 0).astype(int),
                  "southNorth": (offsets[:, 1] >= 0).astype(int)}
    by_partition = {name: np.bincount(labels[:-1][support[:-1]], minlength=4 if name == "quadrants" else 2).tolist()
                    for name, labels in partitions.items()}
    if any(min(counts) >= 8 for counts in by_partition.values()):
        for blur in (0, 1):
            cross[str(blur)] = float(spearmanr(*(profiles[root, blur][:-1][support[:-1]] for root in PINS)).statistic)
        for band, durations in bands.items():
            for a, b in ((348, 465), (465, 348)):
                for (root, blur), signal in profiles.items():
                    rho = spearmanr(signal[:-1][support[:-1]], np.diff(durations[b][:-1], axis=1).ravel()[support[:-1]])
                    for name, labels in partitions.items():
                        if min(by_partition[name]) >= 8:
                            checks.append({"band": band, "trainingSeconds": a, "testingSeconds": b,
                                           "wfpc2Exposure": root, "addedBlurFwhmArcsec": blur, "partition": name,
                                           "spearmanWithTestDelta": float(rho.statistic),
                                           "models": transfer(durations[a], durations[b], plane, signal, support, labels)})
    result = {"protocol": "BKL046_N11B_MORPHOLOGY_WFPC2_F656N_V1", "protocolSha256": PROTOCOL_PIN,
              "wfpc2ExposurePins": PINS, "exposureStartMjd": times, "priorIndependentWfpc2Visits": 1,
              "commonCoverage": coverage.tolist(), "offsetsEastNorthArcsec": offsets.tolist(),
              "matchedGridAperturesByQuadrant": quadrant_counts.tolist(), "matchedScienceCenter": bool(support[-1]),
              "extensionSha256": EXTENSION_PIN, "matchedGridAperturesByPartition": by_partition,
              "independentExposureTemplateAgreement": cross, "checks": checks,
              "absoluteFluxCalibratedAcrossInstruments": False,
              "physicalAttribution": False, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
