from collections import Counter
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, path.name)
    return raw


def fractions(np, dx, dy, radius):
    offsets = np.linspace(-0.4, 0.4, 5)
    return np.mean((dx[:, None, None] + offsets[None, :, None])**2 +
                   (dy[:, None, None] + offsets[None, None, :])**2 <= radius**2, axis=(1, 2))


def shape(np, signal, dx, dy, valid, scale):
    r = np.hypot(dx, dy) * scale
    core = r <= 4
    if (valid & core).sum() < .85 * core.sum():
        return None
    use = core & valid
    w = signal[use].clip(min=0)
    if w.sum() <= 0:
        return None
    xy = np.stack((dx[use] * scale, dy[use] * scale))
    moment = (xy * w) @ xy.T / w.sum()
    eig = np.linalg.eigvalsh(moment)
    if eig[0] <= 0:
        return None
    flux = []
    for ap in (3, 5):
        aperture = fractions(np, dx, dy, ap / scale)
        if aperture[valid].sum() < .90 * aperture.sum():
            return None
        flux.append(float(signal[valid] @ aperture[valid]))
    if flux[1] <= 0:
        return None
    return dict(momentFwhmArcsec=float(np.sqrt(8 * np.log(2) * np.mean(eig))),
                axisRatio=float(np.sqrt(eig[0] / eig[1])),
                annularFluxFraction=1 - flux[0] / flux[1])


def stellar_shape(np, images, anchor, scale, lib, config):
    science, mask = images
    image, _, wcs = science
    flags, _, offset_wcs = mask
    center_x, center_y = anchor
    ix, iy = round(center_x), round(center_y)
    half = int(np.ceil(11 / scale))
    if ix - half < 0 or iy - half < 0 or ix + half >= image.shape[1] or iy + half >= image.shape[0]:
        return None, "image_edge"
    yy, xx = np.mgrid[iy-half:iy+half+1, ix-half:ix+half+1]
    x, y = xx.ravel(), yy.ravel()
    fmx, fmy = lib["pixels"](offset_wcs, wcs.pixel_to_world(x, y))
    mx, my = np.rint((fmx, fmy)).astype(int)
    require(np.max(np.abs(fmx - mx)) < .02 and np.max(np.abs(fmy - my)) < .02 and
            np.all(mx - x == mx[0] - x[0]) and np.all(my - y == my[0] - y[0]), "mask map")
    data = image[y, x].astype(float)
    inside = lib["in_bounds"]((mx, my), flags.shape)
    valid = np.zeros(len(x), bool)
    clean = np.zeros(len(x), bool)
    bits = flags[my[inside], mx[inside]].astype(np.int64)
    valid[inside] = ((bits & ~config["allowedSourceMaskBits"]) == 0) & np.isfinite(data[inside])
    clean[inside] = (bits == config["backgroundMask"]) & np.isfinite(data[inside])
    dx, dy = x - center_x, y - center_y
    r = np.hypot(dx, dy) * scale
    background = (r >= 7) & (r <= 10)
    if (clean & background).sum() < .7 * background.sum():
        return None, "background_mask"
    samples = data[clean & background]
    median = np.median(samples)
    noise = 1.4826 * np.median(np.abs(samples - median))
    signal = data - median
    core = (r <= 3.25) & valid
    if core.sum() < .85 * (r <= 3.25).sum():
        return None, "centroid_mask"
    positive = signal[core].clip(min=0)
    if positive.sum() <= 20 * max(noise, 1e-8) * np.sqrt(core.sum()):
        return None, "signal"
    cx, cy = (np.average(v[core], weights=positive) for v in (dx, dy))
    if np.hypot(cx, cy) * scale > 1.5:
        return None, "centroid_offset"
    result = shape(np, signal, dx - cx, dy - cy, valid, scale)
    if result is None:
        return None, "aperture_support"
    return result, None


def main(root, data, stamp, reference, local, output):
    raw_plan = (root / "protocollo.json").read_bytes()
    config = json.loads(raw_plan)
    gaussian = json.loads(pinned(reference / "protocollo.json", config["gaussianProtocolSha256"]))
    before = json.loads(pinned(data / "riscontro-finale.json", gaussian["reportSha256"]))
    catalogue = list(csv.DictReader(StringIO(pinned(root / "ps1-m20.csv",
                                                   config["catalogSha256"]).decode("utf-8-sig"))))
    lib = dict(__name__="native_sampler")
    sampler = local / "misura.py"
    exec(compile(pinned(sampler, gaussian["samplerSha256"]), str(sampler), "exec"), lib)
    np, fits, SkyCoord, u = (lib[k] for k in ("np", "fits", "SkyCoord", "u"))
    plan = json.loads(pinned(local / "protocollo.json", gaussian["samplingPlanSha256"]))
    require(len(catalogue) == len({row["objID"] for row in catalogue}) and len(catalogue) < 10000,
            "catalogue completeness")
    positions = SkyCoord([float(r["raMean"]) for r in catalogue], [float(r["decMean"]) for r in catalogue],
                         unit="deg", frame="icrs")
    origin = SkyCoord(*plan["target"], unit="deg", frame="icrs")
    separations = positions.separation(origin).arcsec
    require(np.max(separations) <= 190.001, "catalogue field")
    mag = np.array([float(r["rMeanPSFMag"]) for r in catalogue])
    candidates = []
    for i, row in enumerate(catalogue):
        rmin, rmax = config["candidateMagnitude"]
        if not (separations[i] <= config["localRadiusArcsec"] and rmin <= mag[i] <= rmax
                and int(row["nr"]) >= config["minimumRDetections"]
                and 0 < float(row["rMeanPSFMagErr"]) <= config["maxMagnitudeError"]
                and abs(mag[i] - float(row["rMeanKronMag"])) <= config["maxPSFMinusKronAbsolute"]):
            continue
        radii = positions.separation(positions[i]).arcsec
        other = np.arange(len(catalogue)) != i
        close = (radii < config["isolationArcsec"]) & (mag > 0) & \
                (mag <= mag[i] + config["neighbourMagnitudeDelta"]) & other
        if not close.any():
            candidates.append(i)
    require(candidates, "catalogue selection")
    centres = positions[candidates]
    index = {}
    for name, digest in gaussian["manifests"].items():
        manifest = json.loads(pinned(data / name, digest))
        if isinstance(manifest, dict):
            manifest = [manifest]
        for row in manifest:
            key = row["ref"], row["kind"]
            require((name == "acquisizione.json" and key not in index) or
                    (name != "acquisizione.json" and index[key].get("unavailable")), "manifest linkage")
            index[key] = row
    refs = {p[k] for p in before["pairs"] for k in ("baseline", "comparison")}
    require(len(refs) == 56 and len(index) == 112, "roster")
    stamp_index = {r["ref"]: r for r in json.loads(
        pinned(stamp / "acquisizione.json", config["archiveIndexSha256"])) if r["exit"] == 0}
    visits = {}
    for ref in sorted(refs):
        images = []
        for kind in ("sciimg", "mskimg"):
            row = index[ref, kind]
            require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
            images.append(lib["read_image"](data / row["file"], row["sha256"]))
        science, mask = images
        lib["sample"](science, mask, centres)
        wcs = science[2]
        scale = np.sqrt(np.prod(np.linalg.norm(wcs.pixel_scale_matrix, axis=0))) * 3600
        coord = lib["pixels"](wcs, centres).T
        accepted, errors = {}, Counter()
        for i, anchor in zip(candidates, coord, strict=True):
            result, reason = stellar_shape(np, images, anchor, scale, lib, config)
            if result is None:
                errors[reason] += 1
            else:
                accepted[catalogue[i]["objID"]] = result
        record = dict(accepted=accepted, rejects=errors)
        if ref in stamp_index:
            s = stamp_index[ref]
            with fits.open(BytesIO(pinned(stamp / "stampe" / s["file"], s["sha256"]))) as ff:
                values = np.array(ff[0].data, dtype=float)
            y, x = np.indices(values.shape, dtype=float)
            x, y = x.ravel() - (values.shape[1] - 1) / 2, y.ravel() - (values.shape[0] - 1) / 2
            core = np.hypot(x, y) * scale <= 3.25
            positive = values.ravel()[core].clip(min=0)
            cx, cy = (np.average(v[core], weights=positive) for v in (x, y))
            annulus = (np.hypot(x, y) * scale >= 7) & (np.hypot(x, y) * scale <= 10)
            require(annulus.sum() > 0, "template background")
            pedestal = np.median(values.ravel()[annulus])
            core_signal = (values.ravel()[core] - pedestal).clip(min=0)
            tx, ty = (np.average(v[core], weights=core_signal) for v in (x, y))
            record["centralTemplateLocalPedestal"] = shape(np, values.ravel() - pedestal, x-tx, y-ty,
                                                            np.ones(len(x), bool), scale)
            record["centralTemplate"] = shape(np, values.ravel(), x-cx, y-cy,
                                               np.ones(len(x), bool), scale)
        visits[ref] = record
    metrics = ("momentFwhmArcsec", "axisRatio", "annularFluxFraction")
    pairs = []
    for pair in before["pairs"]:
        a, b = [visits[pair[k]]["accepted"] for k in ("baseline", "comparison")]
        shared = a.keys() & b.keys()
        row = {k: pair[k] for k in ("baseline", "comparison", "group", "year")}
        row["sharedStars"] = len(shared)
        row["medianComparisonMinusBaseline"] = {
            k: float(np.median([b[s][k] - a[s][k] for s in sorted(shared)])) for k in metrics
        } if len(shared) >= 5 else None
        pairs.append(row)
    result = dict(schema="BKL046_M20_LOCAL_PSF_RESULT_V2",
                  protocolSha256=hashlib.sha256(raw_plan).hexdigest(), catalogueRows=len(catalogue),
                  selectedStars=[catalogue[i]["objID"] for i in candidates], visits=visits, pairs=pairs,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))