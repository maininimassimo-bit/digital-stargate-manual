import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
import warnings


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, path.name)
    return raw


def registered(np, signal, dx, dy, valid, grid_x, grid_y):
    # Cell values are ordered by the original contiguous science patch.
    side = int(round(np.sqrt(len(signal))))
    require(side * side == len(signal), "square stellar patch")
    signal, valid = signal.reshape(side, side), valid.reshape(side, side)
    x = grid_x - dx[0]
    y = grid_y - dy[0]
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    require(np.all((ix >= 0) & (iy >= 0) & (ix + 1 < side) & (iy + 1 < side)), "patch bounds")
    fx, fy = x - ix, y - iy
    out = np.zeros(len(x))
    support = np.ones(len(x), bool)
    for ox, oy, weight in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)),
                            (0, 1, (1-fx)*fy), (1, 1, fx*fy)):
        use = valid[iy + oy, ix + ox]
        support &= use | (weight == 0)
        out += weight * np.where(use, signal[iy + oy, ix + ox], 0)
    return np.where(support, out, np.nan)


def stack(np, samples, minimum):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered", category=RuntimeWarning)
        model = np.nanmedian(samples, axis=0)
    return np.where(np.isfinite(samples).sum(axis=0) >= minimum, model, np.nan)


def residuals(np, rows):
    return {key: dict(median=float(np.median([r[key] for r in rows])),
                      medianAbsolute=float(np.median([abs(r[key]) for r in rows])),
                      p90Absolute=float(np.percentile([abs(r[key]) for r in rows], 90)))
            for key in ("momentFwhmArcsec", "axisRatio", "annularFluxFraction")}


def main(root, data, local, reference, sampler_dir, output):
    raw = (root / "protocollo.json").read_bytes()
    cfg = json.loads(raw)
    science_cfg = json.loads(pinned(reference / "protocollo.json", cfg["gaussianProtocolSha256"]))
    star_cfg = json.loads(pinned(local / "protocollo.json", cfg["localProtocolSha256"]))
    baseline = json.loads(pinned(local / "riscontro-finale.json", cfg["localReportSha256"]))
    catalogue = list(csv.DictReader(StringIO(pinned(local / "ps1-m20.csv",
                                                   star_cfg["catalogSha256"]).decode("utf-8-sig"))))
    stars = {r["objID"]: r for r in catalogue}
    lib = dict(__name__="native_sampler")
    sampler = sampler_dir / "misura.py"
    exec(compile(pinned(sampler, science_cfg["samplerSha256"]), str(sampler), "exec"), lib)
    np, SkyCoord = (lib[k] for k in ("np", "SkyCoord"))
    local_code = local / "misura.py"
    source = pinned(local_code, cfg["localCodeSha256"]).decode()
    hook = "    result = shape(np, signal, dx - cx, dy - cy, valid, scale)"
    require(source.count(hook) == 1, "stellar stamp hook")
    captured = []
    def capture(*arrays):
        captured.append(arrays)
    scope = dict(__name__="stellar_tools", capture=capture)
    source = source.replace(hook, hook + "\n    if result is not None:\n        capture(signal, dx-cx, dy-cy, valid)")
    exec(compile(source, str(local_code), "exec"), scope)
    measure, shape, fractions = (scope[k] for k in ("stellar_shape", "shape", "fractions"))

    axis = np.arange(-cfg["halfWidthNativePixels"], cfg["halfWidthNativePixels"] + 1)
    gx, gy = [a.ravel() for a in np.meshgrid(axis, axis)]
    index = {}
    for name, digest in science_cfg["manifests"].items():
        manifest = json.loads(pinned(data / name, digest))
        if isinstance(manifest, dict):
            manifest = [manifest]
        for row in manifest:
            key = row["ref"], row["kind"]
            require((name == "acquisizione.json" and key not in index) or
                    (name != "acquisizione.json" and index[key].get("unavailable")), "manifest linkage")
            index[key] = row
    require(len(index) == 112, "roster")
    visits, total_errors = {}, []
    minimum = cfg["minTrainingStarsPerPixel"]
    for ref, visit in sorted(baseline["visits"].items()):
        images = []
        for kind in ("sciimg", "mskimg"):
            row = index[ref, kind]
            require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
            images.append(lib["read_image"](data / row["file"], row["sha256"]))
        wcs = images[0][2]
        scale = np.sqrt(np.prod(np.linalg.norm(wcs.pixel_scale_matrix, axis=0))) * 3600
        ap = fractions(np, gx, gy, 5 / scale)
        models, rejected = {}, []
        for identifier, old in sorted(visit["accepted"].items()):
            star = stars[identifier]
            coord = SkyCoord(float(star["raMean"]), float(star["decMean"]), unit="deg", frame="icrs")
            anchor = tuple(map(float, wcs.world_to_pixel(coord)))
            captured.clear()
            result, reason = measure(np, images, anchor, scale, lib, star_cfg)
            require(result == old and reason is None and len(captured) == 1, "stellar replay")
            patch = registered(np, *captured[0], gx, gy)
            valid = np.isfinite(patch)
            flux = float(patch[valid] @ ap[valid])
            if ap[valid].sum() < cfg["minCoreSupportFraction"] * ap.sum() or flux <= 0:
                rejected.append(identifier)
                continue
            models[identifier] = patch / flux
        rows, holdout_rejected = [], []
        for identifier, observed in models.items():
            train = [m for name, m in models.items() if name != identifier]
            if len(train) < minimum:
                holdout_rejected.append(identifier)
                continue
            predicted = stack(np, np.stack(train), minimum)
            shared = np.isfinite(predicted) & np.isfinite(observed)
            a, b = [shape(np, values, gx, gy, shared, scale) for values in (observed, predicted)]
            if a is None or b is None:
                holdout_rejected.append(identifier)
                continue
            errors = {k: b[k] - a[k] for k in a}
            rows.append(dict(star=identifier, trainingStars=len(train), commonSamples=int(shared.sum()),
                             observed=a, predicted=b, errors=errors))
            total_errors.append(errors)
        profile = None
        if len(models) >= minimum:
            model = stack(np, np.stack(list(models.values())), minimum)
            good = np.isfinite(model)
            if ap[good].sum() >= cfg["minCoreSupportFraction"] * ap.sum():
                profile = [float(v) if np.isfinite(v) else None for v in model]
        visits[ref] = dict(inputStars=len(visit["accepted"]), usedStars=len(models), holdout=rows,
                           resamplingRejected=rejected, holdoutRejected=holdout_rejected,
                           pixelScaleArcsec=float(scale), normalizedStamp=profile)
    require(len(visits) == 56 and total_errors, "coverage")
    result = dict(schema="BKL046_M20_LOCAL_PSF_KERNEL_HOLDOUT_RESULT_V1",
                  protocolSha256=hashlib.sha256(raw).hexdigest(), stampSide=len(axis),
                  visits=visits, holdoutCount=len(total_errors), errors=residuals(np, total_errors),
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))