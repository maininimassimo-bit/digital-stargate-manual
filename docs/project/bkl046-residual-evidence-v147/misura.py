"""Compare two Gaia coordinate lists with independently measured FLC centroids."""
from collections import Counter
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import warnings


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def catalog(path, expected):
    assert digest(path) == expected
    with path.open(encoding="utf-8-sig", newline="") as stream:
        count = int(next(stream).split(":")[1])
        rows = {row["source_id"]: row for row in csv.DictReader(stream)}
    assert len(rows) == count
    return rows


def helper(path, expected, function):
    scope = {"__name__": "verified_helper"}
    exec(compile(checked(path, expected), str(path), "exec"), scope)
    return scope[function]


def score(np, distance, threshold):
    return dict(median=float(np.median(distance)), p90=float(np.quantile(distance, .9)),
                aboveQuarter=int((distance > threshold).sum()))


def evaluate(np, rows, name, settings):
    held = np.asarray([row["holdout"] for row in rows], dtype=bool)
    result = dict(training=int((~held).sum()), holdout=int(held.sum()))
    if min(result["training"], result["holdout"]) < settings["minimumEach"]:
        return dict(result, state="LOW_COUNTS")
    static = np.asarray([row["static"] for row in rows])
    moved = np.asarray([row["moved"] for row in rows])
    measured = np.asarray([row[name] for row in rows])
    midpoint = (static + moved) / 2
    design = np.column_stack((np.ones(len(rows)), (midpoint - midpoint[~held].mean(axis=0)) / 1000))
    condition = float(np.linalg.cond(design[~held]))
    if condition > settings["maximumAffineCondition"]:
        return dict(result, condition=condition, state="LOW_GEOMETRY")
    assert np.linalg.matrix_rank(design[~held]) == 3

    def fit(matrix, target, two_dimensional):
        weights = np.ones(len(target))
        for _ in range(settings["iterations"]):
            scale = np.sqrt(weights)
            if two_dimensional:
                coefficients = np.linalg.lstsq(matrix * scale[:, None], target * scale[:, None], rcond=None)[0]
                residual = matrix @ coefficients - target
            else:
                scale = np.repeat(scale, 2)
                coefficients = np.linalg.lstsq(matrix * scale[:, None], target.flatten() * scale, rcond=None)[0]
                residual = (matrix @ coefficients).reshape(-1, 2) - target
            radius = np.linalg.norm(residual, axis=1)
            weights = np.minimum(1., settings["huberPixels"] / np.maximum(radius, 1e-12))
        return coefficients

    motion = moved - static
    beta_matrix = np.zeros((len(rows), 2, 7))
    beta_matrix[:, 0, :3] = design
    beta_matrix[:, 1, 3:6] = design
    beta_matrix[:, :, 6] = motion
    flat_design = beta_matrix[~held].reshape(-1, 7)
    assert np.linalg.matrix_rank(flat_design) == 7
    coeff = fit(flat_design, (measured - static)[~held], False)
    candidates = dict(raw2016=static, rawObserved=moved,
                      affine2016=static + design @ fit(design[~held], (measured-static)[~held], True),
                      affineObserved=moved + design @ fit(design[~held], (measured-moved)[~held], True),
                      affineFree=static + (beta_matrix @ coeff))
    errors = {key: np.linalg.norm((value - measured)[held], axis=1) for key, value in candidates.items()}
    delta = errors["affine2016"] - errors["affineObserved"]
    paired = [dict(sourceId=row["id"], **{key: float(err[i]) for key, err in errors.items()})
              for i, row in enumerate(row for row in rows if row["holdout"])]
    return dict(result, state="MEASURED", condition=condition, freeCoefficient=float(coeff[-1]),
                pairedBetterWithObserved=int((delta > 0).sum()),
                pairedMedianImprovementPx=float(np.median(delta)), rows=paired,
                scores={key: score(np, value, settings["quarterPixel"]) for key, value in errors.items()})


def measure(np, wcs, sci, err, dq, reference, shifted, peak, fixed, settings):
    ids = sorted(reference)
    assert reference.keys() == shifted.keys()
    base = np.asarray([(float(reference[k]["ra"]), float(reference[k]["dec"])) for k in ids])
    epoch = np.asarray([(float(shifted[k]["ra"]), float(shifted[k]["dec"])) for k in ids])
    static = np.column_stack(wcs.world_to_pixel_values(*base.T))
    moved = np.column_stack(wcs.world_to_pixel_values(*epoch.T))
    anchors = (static + moved) / 2
    distance = np.linalg.norm(static - moved, axis=1)
    height, width = sci.shape
    finite = np.isfinite(anchors).all(axis=1)
    inside = finite & (anchors[:, 0] >= 8) & (anchors[:, 0] < width - 8)
    inside &= (anchors[:, 1] >= 8) & (anchors[:, 1] < height - 8)
    rows, status = [], Counter()
    for i in np.where(inside)[0]:
        key = ids[i]
        row = reference[key]
        if any(not row[f].strip() for f in ("pmra", "pmdec", "ruwe")) or float(row["ruwe"]) > settings["maximumRUWE"]:
            status["CATALOG_QUALITY"] += 1
            continue
        neighbor = np.linalg.norm(anchors - anchors[i], axis=1)
        neighbor[i] = np.inf
        if np.any(neighbor < settings["isolationPixels"]):
            status["CATALOG_NEIGHBOR"] += 1
            continue
        if distance[i] > settings["maximumSeparationPx"]:
            status["HYPOTHESES_TOO_FAR_FOR_COMMON_ANCHOR"] += 1
            continue
        peak_flag, peak_row = peak(np, sci, err, dq, *anchors[i], settings["peak"])
        fixed_flag, fixed_center = fixed(np, sci, err, dq, anchors[i], 3, settings["fixed"])
        if peak_row is None or fixed_center is None:
            status[peak_flag + "/" + fixed_flag] += 1
            continue
        if np.linalg.norm(np.asarray(peak_row["center"]) - fixed_center) > settings["maximumCenterDisagreementPx"]:
            status["CENTERS_DISAGREE"] += 1
            continue
        rows.append(dict(id=key, holdout=bool(sha256(key.encode()).digest()[0] % 2),
                         static=static[i].tolist(), moved=moved[i].tolist(),
                         peak3=peak_row["center"], fixed7=fixed_center, peak=peak_row["peak"]))
    counts = Counter(tuple(row["peak"]) for row in rows)
    unique = [row for row in rows if counts[tuple(row["peak"])] == 1]
    status["DUPLICATE_PEAK"] = len(rows) - len(unique)
    status["MEASURED"] = len(unique)
    assert sum(status.values()) == int(inside.sum())
    return dict(inside=int(inside.sum()), selection=dict(status),
                matches={name: evaluate(np, unique, name, settings) for name in ("peak3", "fixed7")})


def main():
    root, previous, volume, packages, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(packages))
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np

    assert (astropy.__version__, np.__version__) == ("7.2.0", "2.3.5")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    protocol_path = root / "protocollo.json"
    protocol = json.loads(protocol_path.read_bytes())
    basis = json.loads(checked(previous / "protocollo.json", protocol["previousProtocol"]))
    checked(previous / "riepilogo.json", protocol["previousReport"])
    peak, fixed = (helper(volume / folder / "misura.py", entry["sha"], entry["function"])
                   for folder, entry in protocol["helpers"].items())
    pin = basis["catalogs"]["default"]
    reference = catalog(previous / "catalogo-default.csv", pin["sha"])
    results = {}
    for observation, entry in protocol["exposures"].items():
        pin = basis["catalogs"][entry["catalogue"]]
        shifted = catalog(previous / ("catalogo-" + entry["catalogue"] + ".csv"), pin["sha"])
        path = volume / entry["folder"] / "source" / (observation + "_flc.fits")
        assert digest(path) == basis["products"][observation]["flc"]
        with fits.open(path) as handle:
            assert handle[0].header["ROOTNAME"].lower() == observation
            chips = {}
            for ext in (ext for ext in handle if ext.name == "SCI"):
                assert "GAIAeDR3" in ext.header["WCSNAME"] and ext.header["BUNIT"] == "ELECTRONS"
                wcs = WCS(ext.header, handle).celestial
                chips[str(ext.header["CCDCHIP"])] = measure(
                    np, wcs, ext.data, handle["ERR", ext.ver].data, handle["DQ", ext.ver].data,
                    reference, shifted, peak, fixed, protocol["settings"])
            assert set(chips) == {"1", "2"}
        results[observation] = chips
    report = dict(schema=protocol["schema"], protocolSha256=digest(protocol_path),
                  exposures=results, historicalListsRecovered=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
