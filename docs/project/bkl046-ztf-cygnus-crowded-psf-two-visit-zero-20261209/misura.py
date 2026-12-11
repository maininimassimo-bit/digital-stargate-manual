"""Diagnostic with the two exact Cygnus PSFs that are available."""
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from math import log10
from pathlib import Path
import re
from statistics import median
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def shift_engine(path, digest, np):
    source = pinned(path, digest).decode()
    start = source.index("def shifted_weights(")
    end = source.index("\ndef validate_kernel", start)
    scope = dict(np=np, axis=np.arange(-4, 5))
    exec(compile(source[start:end], str(path), "exec"), scope)
    return scope


def combined_mag(faint, bright):
    return -2.5 * log10(10**(-.4*faint) + 10**(-.4*bright))


def main(assets, archive, reference, orion, runtime, output):
    root = Path(__file__).parent
    authority = "fed21d30e532d91ab9607b626fdcdd5290c2bcb034ac63685eabf5d611404643"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    report = json.loads(pinned(assets / "riscontro-recupero.json", plan["supportReceipt"]))
    acq = json.loads(pinned(assets / "acquisizione.json", plan["acquisition"]))
    recovery = json.loads(pinned(assets / "recupero.json", plan["recovery"]))
    manifest = json.loads(pinned(archive / "acquisizione.json", plan["sourceManifest"]))
    if report["verifiedInputVisits"] != plan["visits"] or report["supportAllFour"] != 21:
        raise ValueError("Frozen partial cohort changed")
    sys.path[:0] = [str(runtime), "O:/BKL046-N6-PSF-scipy-1.16.3/site"]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    from scipy.spatial import cKDTree

    q = shift_engine(orion / "orion.py", plan["shiftEngine"], np)
    q.update(extent=4)
    engine = reference / "verifica.py"
    funcs = {"__file__": str(engine), "__name__": "cygnus_pair_fits"}
    exec(compile(pinned(engine, plan["pairFitter"]), str(engine), "exec"), funcs)
    products = {(row["ref"], row["product"]): row for row in acq["products"] if row["acquired"]}
    for row in recovery:
        if "leaf" in row:
            key = row["ref"], row["product"]
            if key in products:
                raise ValueError("Repeated recovery input")
            products[key] = row
    records = {(row["referenceId"], row["role"]): row for row in manifest["inputs"]}
    pairs = [row for row in report["pairs"] if all(s == "SUPPORT_OK" for s in report["support"][row["faint"]].values())]
    pair_ids = {row[role] for row in pairs for role in ("faint", "bright")}

    catalog = list(csv.DictReader(StringIO(pinned(assets / "ps1.csv", acq["catalog"]["sha256"]).decode("utf-8-sig"))))
    positions = np.array([(float(r["raMean"]), float(r["decMean"])) for r in catalog])
    middle = np.array((314.1342009163, 44.46960787785))
    sky = (positions - middle) * [3600 * np.cos(np.deg2rad(middle[1])), 3600]
    tree = cKDTree(sky)
    control = {}
    for i, row in enumerate(catalog):
        fields = ("rMeanPSFMag", "rMeanPSFMagErr", "rMeanKronMag", "nr")
        if not all(row[key] for key in fields) or row["objID"] in pair_ids:
            continue
        mag, err, kron, detections = (float(row[key]) for key in fields)
        if 15 <= mag <= 19.5 and 0 <= err <= .03 and detections >= 4 and abs(mag-kron) <= .12 \
                and np.linalg.norm(sky[i]) <= plan["candidateRadiusArcsec"] and len(tree.query_ball_point(sky[i], 12)) == 1:
            control[row["objID"]] = (positions[i], mag)

    def read_image(ref, role):
        row = records[ref, role]
        with fits.open(BytesIO(pinned(archive / "ritagli" / row["path"], row["sha256"])), memmap=False) as image:
            plane = image[0]
            return plane.data.copy(), plane.header.copy(), WCS(plane.header).celestial

    axis = q["axis"]
    yy, xx = np.meshgrid(axis, axis, indexing="ij")
    background = np.column_stack((np.ones(xx.size), xx.ravel(), yy.ravel()))
    orthogonal, _ = np.linalg.qr(background)
    grid = np.arange(23) - 11
    control_obs, pair_obs = {}, {}
    for ref in plan["visits"]:
        image, header, iw = read_image(ref, "science")
        mask, _, mw = read_image(ref, "mask")
        log_record = products[ref, "sciimlog.txt"]
        log = pinned(assets / log_record["leaf"], log_record["sha256"])
        zp, = re.findall(rb"absolute photometric calibration zero point = ([\d.]+) mag", log)
        (fwhm, noise), = re.findall(rb"mag-limit from semi-empirical formula = [-\d.]+ mag "
                                    rb"\(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN", log)
        if abs(header["MAGZP"] - float(zp)) > 1e-5 or not float(noise) > 0:
            raise ValueError("Cygnus log and FITS calibration differ")
        visit = dict(ref=ref, zpMag=float(zp), sigmaPixDn=float(noise))
        psf_record = products[ref, "sciimgdaopsfcent.fits"]
        with fits.open(BytesIO(pinned(assets / psf_record["leaf"], psf_record["sha256"])), memmap=False) as hdus:
            if abs(float(fwhm) - hdus[0].header["FWHM"]) > 1e-7:
                raise ValueError("Cygnus log and PSF FWHM differ")
            empirical = np.maximum(hdus[0].data.astype(float), 0)
            empirical /= empirical.sum()
        kernels = {}
        for width in plan["widths"]:
            if width == 1:
                kernels[width] = empirical
            else:
                moved = grid / width
                first = np.stack([np.interp(moved, grid, row, left=0, right=0) for row in empirical])
                resized = np.stack([np.interp(moved, grid, row, left=0, right=0) for row in first.T]).T
                kernels[width] = resized / resized.sum()

        def calibrator(position):
            x, y = iw.world_to_pixel_values(*position)
            mx, my = mw.world_to_pixel_values(*position)
            if not np.isfinite([x, y, mx, my]).all():
                return None
            ix, iy, imx, imy = np.rint([x, y, mx, my]).astype(int)
            if max(abs(x - ix - mx + imx), abs(y - iy - my + imy)) > .02:
                return None
            a, b = image.shape
            c, d = mask.shape
            if not (4 <= ix < b-4 and 4 <= iy < a-4 and 4 <= imx < d-4 and 4 <= imy < c-4):
                return None
            data = image[np.ix_(iy + axis, ix + axis)].astype(float).ravel()
            bits = mask[np.ix_(imy + axis, imx + axis)].astype(np.uint16)
            if not np.isfinite(data).all() or np.any(bits & (0xFFFF ^ 2050)) or data.max() >= .8 * header["SATURATE"]:
                return None
            magnitudes = {}
            for width, kernel in kernels.items():
                try:
                    ts = q["shifted_weights"](kernel, x - ix, y - iy).ravel()
                except ValueError as exc:
                    if str(exc) != "Shifted PSF loses too much modeled flux":
                        raise
                    return None
                projected = ts - orthogonal @ (orthogonal.T @ ts)
                flux = (projected @ data) / (projected @ projected)
                if flux <= 0:
                    return None
                magnitudes[width] = visit["zpMag"] - 2.5 * float(np.log10(flux))
            return magnitudes

        for ident, (position, mag) in control.items():
            value = calibrator(position)
            if value is not None:
                control_obs[ref, ident] = value
        for pair in pairs:
            pair_obs[ref, pair["faint"]] = {
                w: funcs["measure"](q, pair, image, mask, iw, mw, header, visit, kernel)
                for w, kernel in kernels.items()
            }

    selected_controls = [ident for ident in control if all((ref, ident) in control_obs for ref in plan["visits"])]
    width_fits = [pair for pair in pairs if all(fit["status"] == "OK" and fit["faintJointMag"] is not None
                  and fit["brightJointMag"] is not None for ref in plan["visits"]
                  for fit in pair_obs[ref, pair["faint"]].values())]
    folds = []
    for axis_name, coordinate in (("ra", 0), ("dec", 1)):
        order = sorted(selected_controls, key=lambda identifier: (control[identifier][0][coordinate], identifier))
        half = len(order) // 2
        if half < plan["minimumTrain"]:
            raise ValueError("Insufficient independent controls")
        halves = [order[:half], order[half:]]
        for k, (training, held) in enumerate((halves, halves[::-1])):
            if set(training) & (set(held) | pair_ids):
                raise ValueError("Calibration overlap")
            anchor = {ref: median(float(control[i][1] - control_obs[ref, i][1]) for i in training) for ref in plan["visits"]}
            arms = []
            for width in plan["widths"]:
                delta = {ref: median(control_obs[ref, i][1] - control_obs[ref, i][width] for i in training) for ref in plan["visits"]}
                values = []
                for pair in width_fits:
                    ref_f, ref_b = pair["magnitudes"]
                    comp = []
                    for ref in plan["visits"]:
                        fit = pair_obs[ref, pair["faint"]][width]
                        f, b = fit["faintJointMag"], fit["brightJointMag"]
                        base = combined_mag(f, b) - combined_mag(ref_f, ref_b) + anchor[ref]
                        comp.append((base, base + delta[ref], (f-b)-(ref_f-ref_b)))
                    values.append(dict(faint=pair["faint"], separationArcsec=pair["separation"],
                                       common=median(abs(x[0]) for x in comp), recalibrated=median(abs(x[1]) for x in comp),
                                       contrast=median(abs(x[2]) for x in comp)))
                arms.append(dict(width=width, offsets=delta, pairResults=values))
            folds.append(dict(axis=axis_name, side=k, controls=len(training), heldControls=len(held), arms=arms))
    counts = Counter(fit["status"] for result in pair_obs.values() for fit in result.values())
    result = dict(schema=plan["schema"], protocolSha256=authority, analyzedVisits=plan["visits"],
                  initialPairs=len(pairs), completeTwoVisitPairs=len(width_fits), controlStars=len(selected_controls),
                  pairStatusCounts=dict(counts), folds=folds, fourVisitTransferQualified=False,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
