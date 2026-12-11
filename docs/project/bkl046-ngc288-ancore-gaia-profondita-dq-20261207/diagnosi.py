from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import warnings

MATCHER = "625c373a41fb22abdc800130ff10ccc4ec5e70ff3eaef997cfb97c4c2a327e8f"
LONG_REPORT = "82e488369e50dd2aa8779cea7ed613c95de5b1bbd52d63e874df044a744724e8"
LONG_MANIFEST = "ecc76844d429afd960ec909556694a6774aee52efa5b2edd9eb3008b6c151e4a"
EXPOSURES = (("j9l9abyoq", "j9l9abyqq"), ("j9l9ada9q", "j9l9adabq"))


def read(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected digest for {path.name}")
    return raw


def arrays(frame):
    sci, dq, err = frame
    return tuple(SimpleNamespace(section=leaf.data, shape=leaf.shape) for leaf in (sci, err, dq))


def sample(frame, coord, np):
    x, y = np.rint(coord).astype(int)
    height, width = frame[0].shape
    if not (8 <= x < width-8 and 8 <= y < height-8):
        return None
    sl = np.s_[y-8:y+9, x-8:x+9]
    image, err, flags = [data.section[sl] for data in frame]
    yy, xx = np.mgrid[-8:9, -8:9]
    core = (abs(yy) <= 1) & (abs(xx) <= 1)
    sky = (yy**2 + xx**2 >= 36) & np.isin(flags, [0, 64]) & np.isfinite(image)
    if not (sky.sum() >= 20 and np.isfinite(image[core]).all() and
            np.isfinite(err[core]).all() and (err[core] > 0).all()):
        return None
    return dict(signal=float(np.sum(image[core] - np.median(image[sky]))),
                error=float(np.linalg.norm(err[core])),
                dq=flags[core].astype(int).tolist(),
                corePixels=image[core].tolist(), coreErrors=err[core].tolist())


def assess(fitting, cfg, gaia, original, reconstructed, control, do_predict, np, cKDTree):
    lsci, long, lwcs, epoch, fit = control
    ssci, short, swcs, sepoch = reconstructed
    archive = original
    ra, dec, labels, mag, ruwe = fitting["gaia_sky"](gaia, epoch, cfg)
    ra2, dec2, labels2, _, _ = fitting["gaia_sky"](gaia, sepoch, cfg)
    if not np.array_equal(labels, labels2):
        raise ValueError("Gaia identifiers differ across epochs")
    xy = np.column_stack(lwcs.all_world2pix(ra, dec, 0, quiet=True))
    short_xy = np.column_stack(swcs.all_world2pix(ra2, dec2, 0, quiet=True))
    finite = np.isfinite(xy).all(axis=1)
    pre = xy[finite]
    isolated = cKDTree(pre).query_ball_point(pre, cfg["minimumNeighborSeparationPx"], return_length=True) == 1
    select = ((mag[finite] >= 17) & (mag[finite] <= 19.5) & (ruwe[finite] <= cfg["maximumRuWe"])
              & ~np.isin(labels[finite].astype(str), do_predict) & isolated)
    ids = labels[finite][select]
    points = pre[select]
    short_points = short_xy[finite][select]
    coeff = np.asarray(fit["affineDeltaCoefficients"])
    pos = points + np.column_stack((np.ones(len(points)), points / 4096.)) @ coeff
    counters = Counter()
    confirmed = []
    for identifier, predicted, near in zip(ids, pos, short_points, strict=True):
        if not np.isfinite(near).all():
            counters["NONFINITE_SHORT_WCS"] += 1
            continue
        found = fitting["centroid"](*long, predicted, cfg | {"maximumAnchorSearchPx": 1})
        if found is None or np.linalg.norm(found-predicted) > .75:
            counters["LONG_ANCHOR_UNCONFIRMED"] += 1
            continue
        long_sample = sample(long, found, np)
        r = sample(short, near, np)
        a = sample(archive, near, np)
        if any(s is None for s in (long_sample, r, a)):
            counters["SHORT_OR_LONG_CORE_UNAVAILABLE"] += 1
            continue
        if r["corePixels"] != a["corePixels"] or r["coreErrors"] != a["coreErrors"]:
            raise ValueError("Short FLT SCI/ERR core differs")
        if any((x ^ y) & ~4096 for x, y in zip(r["dq"], a["dq"], strict=True)):
            raise ValueError("Short FLT non-4096 mask bits differ")
        confirmed.append(dict(id=str(identifier), shortXY=near.tolist(),
                              archival4096=any(x & 4096 for x in a["dq"]),
                              recalibrated4096=any(x & 4096 for x in r["dq"]),
                              recalibratedAnyOtherFlag=any(x not in (0, 64, 4096, 4160) for x in r["dq"]),
                              predictedShortSNR=long_sample["signal"] * 10 / 130 / r["error"],
                              forcedShortSNR=r["signal"] / r["error"]))
    return dict(candidates=len(ids), excluded=dict(counters), compared=len(confirmed),
                archived4096=sum(r["archival4096"] for r in confirmed),
                recalibrated4096=sum(r["recalibrated4096"] for r in confirmed),
                predictedBelow15=sum(r["predictedShortSNR"] < 15 for r in confirmed),
                forcedBelow15=sum(r["forcedShortSNR"] < 15 for r in confirmed),
                medianPredictedSNR=float(np.median([r["predictedShortSNR"] for r in confirmed])),
                medianForcedSNR=float(np.median([r["forcedShortSNR"] for r in confirmed])),
                sources=confirmed)


def main(base):
    sys.path[:0] = [str(base / "BKL046-ACS-WFC-runtime-7.2.0"),
                    str(base / "BKL046-N6-PSF-scipy-1.16.3" / "site")]
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.spatial import cKDTree
    import numpy as np

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    prior = base / "BKL046-NGC288-Ancore-Gaia-Corrispondenza-20261207" / "associa.py"
    read(prior, MATCHER)
    ops = runpy.run_path(str(prior))
    pinned = ops["pinned"]
    long = base / "BKL046-NGC288-recupero-carica-v1"
    short = base / "BKL046-NGC288-FLT-fotometria-v1"
    transfer = base / "BKL046-NGC288-Ricomposizione-Reale-20261207" / "misura.py"
    pinned(transfer, "loader")
    load = runpy.run_path(str(transfer))
    cfg = json.loads(pinned(long / "astrometria.json", "configuration"))
    pinned(long / "astrometria.py", "astrometry")
    pinned(long / "verifica.py", "scanner")
    fitting = runpy.run_path(str(long / "verifica.py"))["fitting_functions"]()
    gaia = pinned(long / "gaia.xml", "gaia")
    prior_targets = json.loads(pinned(base / "BKL046-NGC288-Ricomposizione-Ancore-Gaia-20261207" /
                                      "riscontro.json", "previous"))["excludedAstrometricTargets"]
    long_report = {r["root"]: r for r in json.loads(read(long / "riscontro.json", LONG_REPORT))["exposures"]}
    long_list = {r["root"]: r for r in json.loads(read(long / "manifest.json", LONG_MANIFEST))}
    short_plan = json.loads(pinned(short / "protocollo.json", "shortPlan"))
    reports = []
    for short_id, long_id in EXPOSURES:
        fit_by_chip = {r["chip"]: r["fit"] for r in long_report[long_id]["registrations"]}
        rec_file, mast_file = (f"inputs/{short_id}{suffix}.fits" for suffix in ("", "-mast"))
        lp = long / long_list[long_id]["name"]
        load["file_pin"](lp, long_list[long_id]["sha256"])
        for src in (rec_file, mast_file):
            load["file_pin"](short / src, short_plan["files"][src])
        with fits.open(lp, memmap=False) as ff, fits.open(short / rec_file, memmap=False) as rec,                 fits.open(short / mast_file, memmap=False) as mast:
            if rec[0].header["EXPSTART"] != mast[0].header["EXPSTART"]:
                raise ValueError("Short FLT epoch differs")
            epochs = [float(Time(h[0].header["EXPSTART"], format="mjd", scale="utc").tcb.jyear)
                      for h in (ff, rec)]
            for chip in (1, 2):
                info = dict(root=short_id, chip=chip, exptime=10)
                raw = [load["load"](obj, info) for obj in (rec, mast)]
                ctrl = load["load"](ff, dict(root=long_id, chip=chip, exptime=130))
                long_wcs = WCS(ctrl[0].header, ff).celestial
                short_wcs = WCS(raw[0][0].header, rec).celestial
                if fit_by_chip[chip]["status"] != "PASS":
                    raise ValueError("Unqualified control astrometry")
                result = assess(fitting, cfg, gaia, arrays(raw[1]),
                                (raw[0][0], arrays(raw[0]), short_wcs, epochs[1]),
                                (ctrl[0], arrays(ctrl), long_wcs, epochs[0], fit_by_chip[chip]),
                                prior_targets, np, cKDTree)
                reports.append(dict(short=short_id, long=long_id, chip=chip, **result))
    return dict(schema="BKL046_NGC288_SHORT_ANCHOR_DEPTH_DQ_V1", comparisons=reports,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))