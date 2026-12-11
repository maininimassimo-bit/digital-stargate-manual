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
        output[star["id"]] = dict(status="ok", magnitudes={
            key: visit["zpMag"] - 2.5 * float(np.log10(flux)) for key, flux in fluxes.items()
        })
    return output, rejected_with_blank_mask


def metrics(np, values):
    center = float(np.median(values))
    return dict(median=center, medianAbsolute=float(np.median(np.abs(values))),
                medianAbsoluteAfterPairShift=float(np.median(np.abs(values - center))),
                p90AbsoluteAfterPairShift=float(np.quantile(np.abs(values - center), .9)))


def main(folder):
    source = folder / "orion.py"
    if sha256(source.read_bytes()).hexdigest() != CODE_SHA:
        raise ValueError("Orion source changed")
    sys.argv[1:] = [str(folder)]
    q = runpy.run_path(str(source))
    np = q["np"]
    stars = catalogue(np, q["ps1"])
    if len({s["id"] for s in stars}) != len(stars):
        raise ValueError("Duplicated reference source")
    summaries = []
    reports = {}
    strict_rejections = {}
    for ref in sorted(q["selected_refs"]):
        reports[ref], strict_rejections[ref] = visit_measurements(q, ref, stars)
    methods = ("empirical", "gaussian")
    for first, second in q["PAIRS"]:
        rows = []
        for star in stars:
            a = reports[first][star["id"]]
            b = reports[second][star["id"]]
            if a["status"] == b["status"] == "ok":
                rows.append(dict(id=star["id"], ps1r=star["r"], first=a["magnitudes"], second=b["magnitudes"]))
        if len(rows) < 20:
            raise ValueError(f"Only {len(rows)} usable paired stars for {first} / {second}")
        differences = {key: np.array([row["second"][key] - row["first"][key] for row in rows])
                       for key in methods}
        centering = {key: np.median(val) for key, val in differences.items()}
        wins = abs(differences["empirical"] - centering["empirical"]) < abs(
            differences["gaussian"] - centering["gaussian"])
        summaries.append(dict(visits=[first, second], commonStars=len(rows), measurements=rows,
                              byMethod={key: metrics(np, val) for key, val in differences.items()},
                              empiricalSmallerCenteredAbsolute=int(wins.sum()),
                              visitStatusCounts={ref: dict(Counter(item["status"] for item in reports[ref].values()))
                                                 for ref in (first, second)}))
    return dict(schema="BKL046_ORION_REAL_STAR_PSF_REPEATABILITY_V1", catalogRows=len(q["ps1"]),
                inputStars=len(stars), pairs=summaries, sourceSha256=CODE_SHA, sourcePins=q["pins"],
                allowedSourceMaskBits=[1, 11], rejectedWithBlankMask={k: v for k, v in strict_rejections.items()},
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))