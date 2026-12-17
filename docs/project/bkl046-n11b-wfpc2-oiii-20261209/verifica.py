"""Compare WFPC2 F656N and F502N templates on the same ACS apertures."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parent
PROTOCOL_PIN = "6c1d35222a2ee734f65282c1fec6e5939bf113cb6ca5d739de47271b2d63dcd6"
OIII = {
    "u3me0103r": "dbadd08ad855ee5d6a4e41abb7812f18634bee87f1f20ee90ea0e4afb152b91c",
    "u3me0104r": "c3a1fd4dd8873cbf8dcce72d99bd969f3ffcf17cdfa10d8fc94f18fffca8dedc",
}


def pinned(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")


def oiii_samples(folder, root, sky):
    path = folder / f"{root}_flt.fits"
    pinned(path, OIII[root])
    with fits.open(path, memmap=True, checksum=True) as hdus:
        hdr = hdus[0].header
        if tuple(hdr[k] for k in ("PROPOSID", "INSTRUME", "FILTNAM1", "ROOTNAME", "EXPTIME")) != (
                6698, "WFPC2", "F502N", root, 600):
            raise ValueError("Unexpected F502N observation")
        science = hdus["SCI", 3]
        if science.header["DETECTOR"] != 3 or science.header["BUNIT"] != "COUNTS":
            raise ValueError("Unexpected WF3 extension")
        data = np.array(science.data, dtype=float) / hdr["EXPTIME"]
        err, dq = (hdus[key, 3].data for key in ("ERR", "DQ"))
        good = np.isfinite(data) & np.isfinite(err) & (err > 0) & (dq == 0)
        wcs = WCS(science.header, hdus).celestial
        x, y = wcs.world_to_pixel(sky)
        finite = np.isfinite(x) & np.isfinite(y)
        ix = np.rint(np.where(finite, x, -1)).astype(int)
        iy = np.rint(np.where(finite, y, -1)).astype(int)
        visible = finite & (ix >= 0) & (iy >= 0) & (ix < data.shape[1]) & (iy < data.shape[0])
        px = iy[visible], ix[visible]
        scale = np.mean(proj_plane_pixel_scales(wcs)) * 3600
        sigma = 1 / (2.354820045 * scale)
        weight = gaussian_filter(good.astype(float), sigma, mode="constant", cval=0)
        total = gaussian_filter(np.where(good, data, 0), sigma, mode="constant", cval=0)
        softened = np.divide(total, weight, out=np.full_like(total, np.nan), where=good & (weight >= 0.8))
        vectors = {}
        for blur, image in ((0, np.where(good, data, np.nan)), (1, softened)):
            samples = np.full(ix.shape, np.nan)
            samples[visible] = image[px]
            vectors[root, blur] = samples
        return vectors, float(hdr["EXPSTART"])


def fit_transfer(before, after, plane, features, coverage, partition):
    grid = coverage.copy()
    grid[-1] = False
    norm = np.median(before[grid, 0])
    y = (before[:, 1] - before[:, 0]) / norm
    z = (after[:, 1] - after[:, 0]) / norm

    def residual(data, train, test):
        mean, sigma = data[train].mean(axis=0), data[train].std(axis=0)
        if np.any(sigma <= 0):
            raise ValueError("Degenerate template")
        p = np.column_stack((plane, (data - mean)/sigma))
        coeff, _, rank, _ = np.linalg.lstsq(p[train], y[train], rcond=None)
        if rank != p.shape[1]:
            raise ValueError("Design lacks column rank")
        return z[test] - p[test] @ coeff

    models = {}
    for model, cols in (("plane", []), ("F656N", [0]), ("F502N", [1]), ("both", [0, 1])):
        x = features[:, cols]
        rms = []
        for q in (0, 1):
            errors = residual(x, grid & (partition != q), grid & (partition == q))
            rms.append(float(np.sqrt(np.mean(errors**2))))
        center = float(residual(x, grid, [-1])[0]) if coverage[-1] else None
        models[model] = {"rmsByHeldHalf": rms, "meanRms": float(np.mean(rms)), "centerResidual": center}
    return models


def main(folder, output):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_PIN)
    previous_dir = ROOT.parent / "BKL046-N11B-Morfologia-WFPC2-20261209"
    previous = previous_dir / "verifica.py"
    pinned(previous, "4b61f19e2ebaa3bab3edc247b5c59e64badf7a6c724a59d2bcc676a611e94b26")
    wfpc2 = runpy.run_path(str(previous))
    pairs = ROOT.parent / "BKL046-N11B-Morfologia-Transfer-20261209/verifica.py"
    pinned(pairs, "de6be08973a80cb8636d5860016d331b9bf4b378b68e274e1bf22db92d29eb89")
    xy, bands, _ = runpy.run_path(str(pairs))["pair_data"]()
    coords = wfpc2["sky_grid"](xy)
    ha, oi, times = {}, {}, {}
    for name in wfpc2["PINS"]:
        values, times[name] = wfpc2["exposure"](name, coords)
        ha.update(values)
    for name in OIII:
        values, times[name] = oiii_samples(folder, name, coords)
        oi.update(values)
    common = np.logical_and.reduce([np.isfinite(x) for x in (*ha.values(), *oi.values())])
    fraction = common.mean(axis=1)
    support = fraction >= 0.8
    partitions = {"westEast": (xy[:, 0] >= 0).astype(int), "southNorth": (xy[:, 1] >= 0).astype(int)}
    by_partition = {name: np.bincount(labels[:-1][support[:-1]], minlength=2).tolist()
                    for name, labels in partitions.items()}
    profiles = {key: wfpc2["summarize"](samples, common) for key, samples in (ha | oi).items()}
    plane = np.column_stack((np.ones(len(xy)), xy/6))
    templates = []
    for blur in (0, 1):
        for ha_name in wfpc2["PINS"]:
            for oiii_name in OIII:
                data = np.column_stack([profiles[x, blur] for x in (ha_name, oiii_name)])
                rho = float(spearmanr(*data[:-1][support[:-1]].T).statistic)
                templates.append((blur, ha_name, oiii_name, data, rho))
    results = [{"band": band, "trainingSeconds": a, "testingSeconds": b,
                "partition": label, "addedBlurFwhmArcsec": blur, "F656N": h, "F502N": o,
                "spearmanBetweenLineMaps": rho,
                "models": fit_transfer(cases[a], cases[b], plane, data, support, labels)}
               for band, cases in bands.items() for a, b in ((348, 465), (465, 348))
               for label, labels in partitions.items() if min(by_partition[label]) >= 8
               for blur, h, o, data, rho in templates]
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps({"protocol": "BKL046_N11B_WFPC2_F656N_F502N_SAME_APERTURES_V1",
                                 "protocolSha256": PROTOCOL_PIN, "F502nExposureSha256": OIII,
                                 "exposureStartMjd": times, "commonCoverage": fraction.tolist(),
                                 "matchedGridAperturesByPartition": by_partition,
                                 "matchedScienceCenter": bool(support[-1]), "checks": results,
                                 "absoluteLineFluxesCalibrated": False, "nativeExecutions": 0,
                                 "physicalAttribution": False, "scientificClosure": False},
                                indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
