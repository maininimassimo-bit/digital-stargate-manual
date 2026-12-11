from collections import Counter
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import warnings

PINS = {
    "astrometry": "01e65bf1b1049f45e82dc5adc1127f2c06c75a6a3f9ed9f8b6434911699c4d18",
    "configuration": "3873c12e061ffb8b8f344cb8c336d5e84e3bb808ff6ba6e6d72198beffb4e95f",
    "gaia": "206aacd0c61fb3fd8be1292ac4a674f7a0be0b6619a7f1135d3bd498ab3920ff",
    "shortPlan": "aeafee080cb431a4525f454ae f2e82baeddc07eb541c51b06a7c0b856f5befe6".replace(" ", ""),
    "previous": "75c4a68e2a4520204303a4de18b351e2c01662af0ca75bba220d943e891a550a",
    "loader": "56131bf17a01ddcd989a7a39426bd0b96a2b37a385503d2abcf42d7c78662d77",
    "scanner": "63dae9108be8f1a7bc81623b1f4602fe678a504275042e222c84832ebb867717",
}


def pinned(path, name):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"{name} digest differs")
    return raw


def detect(sci, err, dq, centroid, config, np, max_filter):
    image = np.asarray(sci.data)
    error = np.asarray(err.data)
    quality = np.isin(dq.data, [0, 64]) & np.isfinite(image) & np.isfinite(error) & (error > 0)
    sky = float(np.median(image[quality]))
    high = quality & (image - sky >= 5 * error)
    candidates = np.argwhere(high & (image == max_filter(np.where(quality, image, -np.inf), size=3)))
    ref = config | {"maximumAnchorSearchPx": 0}
    data, uncertainty, dq_pixels = (SimpleNamespace(section=a, shape=a.shape)
                                    for a in (image, error, np.asarray(dq.data)))
    good = [centroid(data, uncertainty, dq_pixels, (x, y), ref) for y, x in candidates]
    return np.asarray([p for p in good if p is not None]).reshape(-1, 2)


def vote(predicted, measured, tree, np):
    shifts = Counter()
    for pos in predicted:
        offsets = measured[tree.query_ball_point(pos, 32.)] - pos
        shifts.update(set(map(tuple, np.rint(offsets).astype(int))))
    leaders = shifts.most_common(12)
    if not leaders:
        return None, []
    (ux, uy), top = leaders[0]
    rival = max((value for (x, y), value in shifts.items() if (x-ux)**2 + (y-uy)**2 > 4), default=0)
    desc = [dict(shift=[int(x), int(y)], votes=n) for (x, y), n in leaders]
    if top < 12 or top < 2 * rival:
        return None, desc
    return np.array([ux, uy]), desc


def matches(predicted, measured, tree, np):
    distances, index = tree.query(predicted, k=2, distance_upper_bound=3.)
    pairs = [(r, int(i)) for r, ((a, b), (i, _)) in enumerate(zip(distances, index, strict=True))
             if a <= 2.5 and (not np.isfinite(b) or b - a >= .75)]
    used = Counter(i for _, i in pairs)
    return [(r, i) for r, i in pairs if used[i] == 1]


def fit_candidate(ref, measured, tree, is_train, initial, config, np):
    pairs = matches(ref[is_train] + initial, measured, tree, np)
    anchors = ref[is_train][[x for x, _ in pairs]]
    actual = measured[[y for _, y in pairs]]
    if len(anchors) < config["minTraining"]:
        return dict(status="INSUFFICIENT_TRAINING", count=len(anchors))
    design = lambda xy: np.column_stack((np.ones(len(xy)), xy / 4096.))
    model = design(anchors)
    delta = actual - anchors
    used = np.ones(len(anchors), dtype=bool)
    for _ in range(4):
        coeff, _, rank, _ = np.linalg.lstsq(model[used], delta[used], rcond=None)
        if rank != 3:
            return dict(status="DEGENERATE_TRAINING")
        e = np.linalg.norm(delta - model @ coeff, axis=1)
        keep = used & (e <= max(.5, 4 * float(np.median(e[used]))))
        if keep.sum() < config["minTraining"] or np.array_equal(used, keep):
            break
        used = keep
    held = ref[~is_train]
    predicted = held + design(held) @ coeff
    # Holdout associations are measured after the fit is fixed and cannot reuse a training detection.
    assigned = set()
    for r, i in pairs:
        assigned.add(i)
    close = [(i, j) for i, j in matches(predicted, measured, tree, np) if j not in assigned]
    if not close:
        residuals = np.array([])
    else:
        residuals = np.linalg.norm(predicted[[i for i, _ in close]] - measured[[j for _, j in close]], axis=1)
    p90 = float(np.quantile(residuals, .9)) if residuals.size else None
    status = ("PASS" if len(close) >= config["minHoldout"] and p90 <= config["maximumHoldoutP90Px"]
              else "HOLDOUT_FAILED")
    return dict(status=status, training=int(used.sum()), candidateHoldout=len(held), matchedHoldout=len(close),
                medianPx=float(np.median(residuals)) if residuals.size else None,
                p90Px=p90, coefficients=coeff.tolist())


def main(base):
    sys.path[:0] = [str(base / "BKL046-ACS-WFC-runtime-7.2.0"),
                    str(base / "BKL046-N6-PSF-scipy-1.16.3" / "site")]
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.ndimage import maximum_filter
    from scipy.spatial import cKDTree
    import numpy as np

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    long = base / "BKL046-NGC288-recupero-carica-v1"
    short = base / "BKL046-NGC288-FLT-fotometria-v1"
    transfer = base / "BKL046-NGC288-Ricomposizione-Reale-20261207" / "misura.py"
    previous = json.loads(pinned(base / "BKL046-NGC288-Ricomposizione-Ancore-Gaia-20261207" /
                                 "riscontro.json", "previous"))
    pinned(transfer, "loader")
    load = runpy.run_path(str(transfer))
    cfg = json.loads(pinned(long / "astrometria.json", "configuration"))
    cfg["anchorGmag"] = [17, 19.5]
    pinned(long / "astrometria.py", "astrometry")
    pinned(long / "verifica.py", "scanner")
    fitting = runpy.run_path(str(long / "verifica.py"))["fitting_functions"]()
    gaia = pinned(long / "gaia.xml", "gaia")
    plan = json.loads(pinned(short / "protocollo.json", "shortPlan"))
    rows = []
    for old in previous["shortAnchorFits"]:
        root, chip = old["root"], old["chip"]
        rec_name, archive_name = f"inputs/{root}.fits", f"inputs/{root}-mast.fits"
        path, archive = short / rec_name, short / archive_name
        load["file_pin"](path, plan["files"][rec_name])
        load["file_pin"](archive, plan["files"][archive_name])
        with ExitStack() as stack:
            ff = stack.enter_context(fits.open(path, memmap=False))
            aa = stack.enter_context(fits.open(archive, memmap=False))
            info = dict(root=root, chip=chip, exptime=10)
            sci, dq, err = load["load"](ff, info)
            arch_sci, _, arch_err = load["load"](aa, info)
            if (ff[0].header["EXPSTART"] != aa[0].header["EXPSTART"]
                    or not np.array_equal(sci.data, arch_sci.data, equal_nan=True)
                    or not np.array_equal(err.data, arch_err.data, equal_nan=True)):
                raise ValueError("Detector coordinate grid or calibrated pixels differ")
            epoch = float(Time(ff[0].header["EXPSTART"], format="mjd", scale="utc").tcb.jyear)
            ra, dec, ids, g, ruwe = fitting["gaia_sky"](gaia, epoch, cfg)
            px, py = WCS(sci.header, ff).celestial.all_world2pix(ra, dec, 0, quiet=True)
            x, y = WCS(arch_sci.header, aa).celestial.all_world2pix(ra, dec, 0, quiet=True)
            distance = np.hypot(x-px, y-py)
            data = np.column_stack((x, y))
            inside = np.isfinite(data).all(axis=1)
            neighbors = cKDTree(data[inside])
            near = neighbors.query_ball_point(data[inside], cfg["minimumNeighborSeparationPx"], return_length=True)
            pre = data[inside]
            keep = ((near == 1) & (g[inside] >= 17) & (g[inside] <= 19.5)
                    & (ruwe[inside] <= cfg["maximumRuWe"])
                    & ~np.isin(ids[inside].astype(str), previous["excludedAstrometricTargets"])
                    & (pre[:, 0] >= 40) & (pre[:, 0] < sci.shape[1] - 40)
                    & (pre[:, 1] >= 40) & (pre[:, 1] < sci.shape[0] - 40))
            pred = pre[keep]
            train = (np.floor(pred / cfg["tilePx"]).astype(int).sum(axis=1) % 2) == 0
            observed = detect(sci, err, dq, fitting["centroid"], cfg, np, maximum_filter)
            tree = cKDTree(observed)
            shift, leading = vote(pred[train], observed, tree, np)
            alternatives = {"unchangedWcs": fit_candidate(pred, observed, tree, train, np.zeros(2), cfg, np)}
            if shift is not None:
                alternatives["trainingTranslation"] = fit_candidate(pred, observed, tree, train, shift, cfg, np)
            rows.append(dict(root=root, chip=chip, oldFit=old["fit"], candidates=len(pred),
                             detected=len(observed), leadingVotes=leading, alternatives=alternatives,
                             wcsMedianDifferencePx=float(np.median(distance[inside][keep])),
                             wcsP90DifferencePx=float(np.quantile(distance[inside][keep], .9)),
                             sourceWcs=arch_sci.header["WCSNAME"]))
    return dict(schema="BKL046_NGC288_SHORT_ARCHIVAL_WCS_RECALIBRATED_PIXELS_V1", pins=PINS, shortFits=rows,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))