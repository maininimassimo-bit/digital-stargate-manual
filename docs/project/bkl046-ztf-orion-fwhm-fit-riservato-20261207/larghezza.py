from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FACTORS = tuple(i / 100 for i in range(75, 161, 5))
CODE_SHA = "c687688c8bbf398da34451119b29a8a247d67018a9d2630042bf8025497e164f"


def catalogue(np, rows):
    sky = np.array([(float(r["raMean"]), float(r["decMean"])) for r in rows])
    cosdec = np.cos(np.deg2rad(np.median(sky[:, 1])))
    projected = sky * np.array([cosdec, 1]) * 3600
    selected = []
    for i, row in enumerate(rows):
        if not all(row[key] for key in ("rMeanPSFMag", "rMeanPSFMagErr", "rMeanKronMag", "nr")):
            continue
        mag = float(row["rMeanPSFMag"])
        if not (15 <= mag <= 19.5 and 0 <= float(row["rMeanPSFMagErr"]) <= .03
                and int(row["nr"]) >= 4 and abs(mag - float(row["rMeanKronMag"])) <= .12):
            continue
        near = np.sum((projected - projected[i]) ** 2, axis=1) < 12 ** 2
        if np.count_nonzero(near) != 1:
            continue
        selected.append(dict(id=row["objID"], sky=sky[i], r=mag))
    return selected


def visit_measurements(q, ref, stars):
    np = q["np"]
    visit = q["visit"](ref)
    empirical = q["psf_stamp"](visit)
    image, h, image_wcs = q["image_for"](ref, "sciimg")
    mask, _, mask_wcs = q["image_for"](ref, "mskimg")
    if not (h["SATURATE"] > 0 and h["GAIN"] > 0):
        raise ValueError("Invalid metadata")
    axis, phase = q["axis"], q["offsets"]
    yy, xx = np.meshgrid(axis, axis, indexing="ij")
    nuisance = np.column_stack((np.ones(xx.size), xx.ravel(), yy.ravel()))
    sigma = visit["fwhmPix"] / 2.354820045

    def integral(delta):
        return np.exp(-.5 * ((axis[:, None] + phase - delta) / sigma) ** 2).mean(axis=1)

    output = {}
    rejected_with_blank_mask = 0
    for star in stars:
        x, y = image_wcs.world_to_pixel_values(*star["sky"])
        mx, my = mask_wcs.world_to_pixel_values(*star["sky"])
        ix, iy, imx, imy = np.rint([x, y, mx, my]).astype(int)
        cols, rows = axis + ix, axis + iy
        mcols, mrows = axis + imx, axis + imy
        def inside(arr, cols, rows):
            return min(cols[0], rows[0]) >= 0 and cols[-1] < arr.shape[1] and rows[-1] < arr.shape[0]
        if not (inside(image, cols, rows) and inside(mask, mcols, mrows)):
            output[star["id"]] = dict(status="outside")
            continue
        if max(abs(x - ix - mx + imx), abs(y - iy - my + imy)) > .02:
            output[star["id"]] = dict(status="maskGridMismatch")
            continue
        data = image[np.ix_(rows, cols)].astype(float)
        bits = mask[np.ix_(mrows, mcols)].astype(np.uint16)
        rejected_with_blank_mask += int(np.any(bits != 0))
        if not np.isfinite(data).all() or np.any(bits & (0xFFFF ^ 2050)):
            output[star["id"]] = dict(status="maskedOrNonfinite")
            continue
        if data.max() >= .8 * h["SATURATE"]:
            output[star["id"]] = dict(status="nearSaturation")
            continue
        dx, dy = x - ix, y - iy
        native = q["shifted_weights"](empirical, dx, dy)
        gaussian = np.outer(integral(dy), integral(dx))
        gaussian /= gaussian.sum()
        fluxes = {key: q["fit_projected"](data.ravel(), profile.ravel(), nuisance)[0]
                  for key, profile in (("empirical", native), ("gaussian", gaussian))}
        if min(fluxes.values()) <= 0:
            output[star["id"]] = dict(status="nonpositiveFit", fluxes=fluxes)
            continue
        span, _ = np.linalg.qr(nuisance)
        measured = data.ravel()
        centered = measured - span @ (span.T @ measured)
        energy = float(centered @ centered)
        if energy <= 0:
            raise ValueError("Constant stellar data after removal of background")

        def model(profile):
            p = profile.ravel()
            p = p - span @ (span.T @ p)
            flux = float((p @ centered) / (p @ p))
            residual = centered - flux * p
            return dict(relativeLoss=float(residual @ residual) / energy,
                        mag=visit["zpMag"] - 2.5 * float(np.log10(flux)) if flux > 0 else None)

        # The catalog position remains fixed for the entire width grid.
        grid = {}
        for factor in FACTORS:
            p = np.outer(np.exp(-.5 * ((axis[:, None] + phase - dy) / (factor * sigma)) ** 2).mean(axis=1),
                         np.exp(-.5 * ((axis[:, None] + phase - dx) / (factor * sigma)) ** 2).mean(axis=1))
            p /= p.sum()
            grid[factor] = model(p)
        output[star["id"]] = dict(status="ok", magnitudes={
            key: visit["zpMag"] - 2.5 * float(np.log10(flux)) for key, flux in fluxes.items()
        }, grid=grid, empirical=model(native))
    return output, rejected_with_blank_mask


def metrics(np, values):
    center = float(np.median(values))
    return dict(median=center, medianAbsolute=float(np.median(np.abs(values))),
                medianAbsoluteAfterPairShift=float(np.median(np.abs(values - center))),
                p90AbsoluteAfterPairShift=float(np.quantile(np.abs(values - center), .9)))


def main(folder, baseline_path):
    source = folder / "orion.py"
    if sha256(source.read_bytes()).hexdigest() != CODE_SHA:
        raise ValueError("Orion source changed")
    baseline_bytes = baseline_path.read_bytes()
    baseline_sha = "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6"
    if sha256(baseline_bytes).hexdigest() != baseline_sha:
        raise ValueError("Pinned star baseline changed")
    baseline = json.loads(baseline_bytes)
    sys.argv[1:] = [str(folder)]
    q = runpy.run_path(str(source))
    np = q["np"]
    stars = catalogue(np, q["ps1"])
    if len(stars) != baseline["inputStars"] or q["pins"] != baseline["sourcePins"]:
        raise ValueError("Changed source or roster")
    reports = {ref: visit_measurements(q, ref, stars)[0] for ref in sorted(q["selected_refs"])}
    ids = set.intersection(*({row["id"] for row in pair["measurements"]} for pair in baseline["pairs"]))
    if len(ids) != 79:
        raise ValueError("Calibration roster changed")
    for pair in baseline["pairs"]:
        for row in pair["measurements"]:
            for ref, visit in zip(pair["visits"], ("first", "second"), strict=True):
                fit = reports[ref][row["id"]]
                if (fit["status"] != "ok" or fit["magnitudes"] != row[visit]
                        or not np.isclose(fit["grid"][1.]["mag"], row[visit]["gaussian"],
                                          atol=1e-10, rtol=0)):
                    raise ValueError("Fixed-profile control changed")
    all_splits = {}
    catalogue_rows = {row["objID"]: row for row in q["ps1"]}
    for axis, key in (("ra", "raMean"), ("dec", "decMean")):
        ranked = sorted(ids, key=lambda identifier: (float(catalogue_rows[identifier][key]), identifier))
        lower, upper = ranked[:39], ranked[39:]
        folds = {}
        for fold, train, held in (("low", lower, upper), ("high", upper, lower)):
            trained = {}
            held_predictions = {}
            for ref, visit in reports.items():
                scores = {factor: float(np.median([visit[i]["grid"][factor]["relativeLoss"] for i in train]))
                          for factor in FACTORS}
                picked = min(FACTORS, key=lambda factor: (scores[factor], abs(1 - factor)))
                trained[ref] = dict(factor=picked, onGridBoundary=picked in (FACTORS[0], FACTORS[-1]),
                                    trainingMedianLoss=scores[picked])
                held_predictions[ref] = {i: {"empirical": visit[i]["empirical"],
                                             "gaussian": visit[i]["grid"][1.],
                                             "calibratedWidth": visit[i]["grid"][picked]} for i in held}
            pairs = []
            for pair in baseline["pairs"]:
                a, b = pair["visits"]
                values = {}
                for method in ("empirical", "gaussian", "calibratedWidth"):
                    first = [held_predictions[a][i][method] for i in held]
                    second = [held_predictions[b][i][method] for i in held]
                    valid = [n for n, (x, y) in enumerate(zip(first, second, strict=True))
                             if x["mag"] is not None and y["mag"] is not None]
                    if len(valid) != len(held):
                        raise ValueError("Held-out negative flux")
                    delta = np.array([second[n]["mag"] - first[n]["mag"] for n in valid])
                    values[method] = dict(repeatability=metrics(np, delta), heldOutMedianLoss=[
                        float(np.median([row["relativeLoss"] for row in rows])) for rows in (first, second)])
                pairs.append(dict(visits=[a, b], byMethod=values))
            folds[fold] = dict(trainingIds=train, heldIds=held, visitWidths=trained, pairs=pairs)
        all_splits[axis] = folds
    return dict(schema="BKL046_ORION_HELDOUT_GAUSSIAN_WIDTH_V1", baselineSha256=baseline_sha,
                baselineReplayed=True, commonStars=len(ids), splits=all_splits,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True, allow_nan=False))