from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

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


def choose_center(np, data, nuisance, profile_at, dx, dy):
    # Residualize the unchanged affine background before fitting the amplitude.
    span, _ = np.linalg.qr(nuisance)
    data = data - span @ (span.T @ data)
    offsets = (0., -.2, .2, -.4, .4, -.6, .6)
    best = None
    for ox in offsets:
        for oy in offsets:
            p = profile_at(dx + ox, dy + oy).ravel()
            p = p - span @ (span.T @ p)
            flux = float((p @ data) / (p @ p))
            residual = data - flux * p
            loss = float(residual @ residual)
            if best is None or loss < best[0]:
                best = (loss, flux, ox, oy)
    _, flux, ox, oy = best
    return dict(flux=flux, offset=[ox, oy], boundary=max(abs(ox), abs(oy)) == .6)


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
        def normal_gaussian(x, y):
            p = np.outer(integral(y), integral(x))
            return p / p.sum()

        shifted = {
            key: choose_center(np, data.ravel(), nuisance, profile, dx, dy)
            for key, profile in (("empirical", lambda x, y: q["shifted_weights"](empirical, x, y)),
                                 ("gaussian", normal_gaussian))
        }
        for item in shifted.values():
            item["magnitude"] = (visit["zpMag"] - 2.5 * float(np.log10(item["flux"]))
                                 if item["flux"] > 0 else None)
        output[star["id"]] = dict(status="ok", magnitudes={
            key: visit["zpMag"] - 2.5 * float(np.log10(flux)) for key, flux in fluxes.items()
        }, shifted=shifted)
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
    summaries = []
    for (first, second), pair in zip(q["PAIRS"], baseline["pairs"], strict=True):
        if [first, second] != pair["visits"]:
            raise ValueError("Pair order changed")
        rows = []
        for star in pair["measurements"]:
            identifier = star["id"]
            fits = [reports[ref][identifier] for ref in (first, second)]
            for fit, key in zip(fits, ("first", "second"), strict=True):
                if fit["status"] != "ok" or fit["magnitudes"] != star[key]:
                    raise ValueError("Fixed-center magnitudes differ from baseline")
            rows.append(dict(id=identifier, first=fits[0]["shifted"], second=fits[1]["shifted"]))
        by_method = {}
        for method in ("empirical", "gaussian"):
            fixed = np.array([s["second"][method] - s["first"][method] for s in pair["measurements"]])
            estimable = [i for i, row in enumerate(rows)
                         if all(row[v][method]["magnitude"] is not None for v in ("first", "second"))]
            recovered = np.array([rows[i]["second"][method]["magnitude"] - rows[i]["first"][method]["magnitude"]
                                  for i in estimable])
            shifts = [row[visit][method] for row in rows for visit in ("first", "second")]
            by_method[method] = dict(fixed=metrics(np, fixed[estimable]), adjusted=metrics(np, recovered),
                                    negativeFits=len(rows)-len(estimable),
                                    boundary=sum(s["boundary"] for s in shifts),
                                    medianShiftPixels=float(np.median([np.linalg.norm(s["offset"]) for s in shifts])))
        summaries.append(dict(visits=pair["visits"], commonStars=len(rows), byMethod=by_method, fits=rows))
    return dict(schema="BKL046_ORION_FREE_CENTROID_PROFILE_V1", baselineSha256=baseline_sha,
                baselineReplayed=True, pairs=summaries, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True, allow_nan=False))