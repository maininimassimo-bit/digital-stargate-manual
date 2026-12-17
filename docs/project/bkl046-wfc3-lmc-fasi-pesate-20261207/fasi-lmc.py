"""Compare physically weighted phase conditioning on an independent LMC visit."""
from hashlib import file_digest, sha256
from itertools import combinations, product
import json
from pathlib import Path
import runpy
import sys
import warnings

MANIFEST = "4c991b933c69c65671b8054762857f0c54c43ce40cf6e92262eec1e1a1d3c68d"
WEIGHT_CODE = "379cae9b1feb69964cc5f12ea56da658251fcdd5443935633c0a5a08f026a73c"


def verified(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Pin mismatch: {path.name}")
    return path


def frames(root, fits):
    manifest = json.loads(verified(root / "acquisition.json", MANIFEST).read_bytes())
    entries = []
    for item in manifest["entries"]:
        path = verified(root / "source" / item["file"], item["sha256"])
        if path.stat().st_size != item["bytes"]:
            raise ValueError("File length")
        h = fits.getheader(path, 0)
        if (h["INSTRUME"], h["DETECTOR"], h["PROPOSID"], h["FILTER"], h["EXPTIME"],
                h["EXPFLAG"], h["ROOTNAME"].lower() + "_flc.fits") != (
                "WFC3", "UVIS", 17905, "F606W", 350., "NORMAL", item["file"]):
            raise ValueError("Exposure identity")
        entries.append((h["EXPSTART"], h["EXPEND"], h["ROOTNAME"].lower(), path))
    entries.sort()
    if len(entries) != 5 or len({e[2][:6] for e in entries}) != 1 or entries[-1][1] - entries[0][0] > .16:
        raise ValueError("Unexpected visit span")
    return entries


def chip_data(fits, WCS, path, chip):
    with fits.open(path, memmap=False) as ff:
        sci, = [hdu for hdu in ff if hdu.name == "SCI" and hdu.header["CCDCHIP"] == chip]
        w = WCS(sci.header, fobj=ff).celestial
        dq = ff["DQ", sci.ver].data
        err = ff["ERR", sci.ver]
        if sci.header["BUNIT"] != "ELECTRONS" or err.header["BUNIT"] != "ELECTRONS":
            raise ValueError("Signal unit")
        sigma = err.data.astype(float) * float(sci.header["PHOTFLAM"]) / float(ff[0].header["EXPTIME"])
    return w, dq, sigma


def projection(np, base, world, grid, data):
    w, dq, sigma = data
    pix = np.column_stack(w.world_to_pixel_values(*world))
    finite = np.isfinite(pix).all(axis=1)
    ix, iy = np.rint(np.where(np.isfinite(pix), pix, -1000)).astype(int).T
    seen = finite & (ix >= 1) & (iy >= 1) & (ix < dq.shape[1] - 1) & (iy < dq.shape[0] - 1)
    clear = np.zeros(len(grid), dtype=bool)
    clear[seen] = np.logical_and.reduce([dq[iy[seen]+dy, ix[seen]+dx] == 0
                                         for dx, dy in product((-1, 0, 1), repeat=2)])
    noise = np.full(len(grid), np.nan)
    noise[seen] = sigma[iy[seen], ix[seen]]
    valid = clear & np.isfinite(noise) & (noise > 0)
    offset = np.full(grid.shape, np.nan)
    back = np.column_stack(base.world_to_pixel_values(*w.pixel_to_world_values(ix[seen], iy[seen])))
    offset[seen] = (back - grid[seen] + .5) % 1 - .5
    return (seen, clear, valid, offset, noise)


def controls(np, ratio):
    ideal = np.array([[0, 0], [.5, 0], [0, .5], [.5, .5]])
    return abs(ratio(np, ideal, np.ones(4)) - 1) < 1e-12 and ratio(np, np.zeros_like(ideal), np.ones(4)) < 1e-12


def compare(np, ratio, phase, sigma):
    if not len(sigma):
        return dict(state="NO_COMMON_SUPPORT", positions=0)
    sigma = sigma / np.median(sigma, axis=1)[:, None]
    equal = ratio(np, phase, np.ones_like(sigma))
    weighted = ratio(np, phase, sigma)
    ep, wp = equal >= .1, weighted >= .1
    return dict(state="MEASURED", positions=len(sigma), equalPass=int(ep.sum()), weightedPass=int(wp.sum()),
                upward=int((~ep & wp).sum()), downward=int((ep & ~wp).sum()),
                equalMedian=float(np.median(equal)), weightedMedian=float(np.median(weighted)))


def experiment(root, weight_code, deps):
    sys.path.insert(0, str(deps))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    warnings.filterwarnings("ignore", category=FITSFixedWarning)

    ratio = runpy.run_path(str(verified(weight_code, WEIGHT_CODE)))["ratio"]
    if not controls(np, ratio):
        raise ValueError("Analytic controls")
    captures = frames(root, fits)
    ids = [row[2] for row in captures]
    results = []
    for chip in (1, 2):
        data = chip_data(fits, WCS, captures[0][3], chip)
        base, dq, _ = data
        x = np.rint(np.linspace(.20, .80, 11) * (dq.shape[1] - 1)).astype(int)
        y = np.rint(np.linspace(.20, .80, 9) * (dq.shape[0] - 1)).astype(int)
        xx, yy = np.meshgrid(x, y)
        grid = np.column_stack((xx.ravel(), yy.ravel()))
        world = base.pixel_to_world_values(*grid.T)
        measurements = [projection(np, base, world, grid, data)]
        del data, dq
        for row in captures[1:]:
            measurements.append(projection(np, base, world, grid, chip_data(fits, WCS, row[3], chip)))
        seen, clear, valid, phase, sigma = (np.stack(series, axis=1) for series in zip(*measurements, strict=True))
        shared = valid.all(axis=1)
        if not np.isfinite(phase[shared]).all():
            raise ValueError("Invalid projected phase on common support")
        cases = []
        for members in (*combinations(range(5), 4), tuple(range(5))):
            own = valid[:, members].all(axis=1)
            cases.append(dict(frames=[ids[k] for k in members],
                              inBounds=int(seen[:, members].all(axis=1).sum()),
                              cleanDq=int(clear[:, members].all(axis=1).sum()),
                              ownSupport=compare(np, ratio, phase[own][:, members], sigma[own][:, members]),
                              sharedSupport=compare(np, ratio, phase[shared][:, members], sigma[shared][:, members])))
        rows = [dict(pixel=xy.tolist(), inBounds=b.tolist(), cleanDq=c.tolist(), valid=v.tolist())
                for xy, b, c, v in zip(grid, seen, clear, valid, strict=True)]
        results.append(dict(chip=chip, sharedPositions=int(shared.sum()), cases=cases, grid=rows))
    return dict(schema="BKL046_WFC3_LMC_INDEPENDENT_WEIGHTED_DITHER_V1", results=results, inputsSha256=MANIFEST,
                exposures=ids, visitSpanDays=captures[-1][1]-captures[0][0], phaseControlsPassed=True,
                independentField=True, empiricallyPerturbed=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(experiment(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
