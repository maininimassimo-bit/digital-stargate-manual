import hashlib
from io import BytesIO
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


def kernel(raw, mode, np, fits):
    with fits.open(BytesIO(raw), memmap=False) as ff:
        image = np.array(ff[0].data, dtype=float)
    require(image.ndim == 2 and all(n % 2 for n in image.shape), "stamp shape")
    require(np.isfinite(image).all() and abs(image.sum() - 1) < 1e-5, "normalized stamp")
    y, x = np.indices(image.shape, dtype=int)
    x -= (image.shape[1] - 1) // 2
    y -= (image.shape[0] - 1) // 2
    keep = image > 0
    positive_mass = float(image[keep].sum())
    if mode == "positiveCoreThreePixels":
        keep &= np.hypot(x, y) <= 3
    mass = float(image[keep].sum())
    require(mass > 0, "positive template")
    # Convolution reflects the source offsets around the output sample.
    terms = [(-int(dx), -int(dy), float(w / mass)) for dx, dy, w in
             zip(x[keep], y[keep], image[keep], strict=True)]
    return terms, mass / positive_mass


def cross(science, mask, sky, terms, lib):
    image, _, wcs = science
    flags, _, mask_wcs = mask
    np, pixels, in_bounds = (lib[k] for k in ("np", "pixels", "in_bounds"))
    coord = np.rint(pixels(wcs, sky)).astype(int)
    eligible = np.flatnonzero(in_bounds(coord, image.shape))
    center = coord[:, eligible]
    float_mask = pixels(mask_wcs, wcs.pixel_to_world(*center))
    mask_center = np.rint(float_mask).astype(int)
    require(np.max(np.abs(float_mask - mask_center)) < .02 and np.all(
        mask_center - center == (mask_center - center)[:, :1]), "native alignment")
    total = np.zeros(len(eligible))
    mass = np.zeros(len(eligible))
    for dx, dy, weight in terms:
        delta = np.array([[dx], [dy]])
        p, q = center + delta, mask_center + delta
        here = np.flatnonzero(in_bounds(p, image.shape) & in_bounds(q, flags.shape, margin=1))
        mx, my = q[:, here]
        v = image[p[1, here], p[0, here]]
        good = np.isfinite(v)
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                good &= flags[my + oy, mx + ox] == 0
        total[here[good]] += weight * v[good].astype(float)
        mass[here[good]] += weight
    result, coverage = np.full(len(sky), np.nan), np.zeros(len(sky))
    support = mass > 0
    coverage[eligible] = mass
    result[eligible[support]] = total[support] / mass[support]
    return result, coverage


def main(root, data, stamp, reference, local, output):
    raw_protocol = (root / "protocollo.json").read_bytes()
    protocol = json.loads(raw_protocol)
    cfg = json.loads(pinned(reference / "protocollo.json", protocol["gaussianProtocolSha256"]))
    model = json.loads(pinned(stamp / "riscontro.json", protocol["empiricalReportSha256"]))
    stamp_index = {r["ref"]: r for r in json.loads(
        pinned(stamp / "acquisizione.json", protocol["archiveIndexSha256"])) if r["exit"] == 0}
    require(stamp_index.keys() == model["stamps"].keys(), "complete stamp subset")
    lib = dict(__name__="native_sampler")
    sampler = local / "misura.py"
    exec(compile(pinned(sampler, cfg["samplerSha256"]), str(sampler), "exec"), lib)
    np, fits, u, SkyCoord = (lib[x] for x in ("np", "fits", "u", "SkyCoord"))
    plan = json.loads(pinned(local / "protocollo.json", cfg["samplingPlanSha256"]))
    before = json.loads(pinned(data / "riscontro-finale.json", cfg["reportSha256"]))
    index = {}
    for name, digest in cfg["manifests"].items():
        manifest = json.loads(pinned(data / name, digest))
        if isinstance(manifest, dict):
            manifest = [manifest]
        for row in manifest:
            key = row["ref"], row["kind"]
            require((name == "acquisizione.json" and key not in index) or
                    (name != "acquisizione.json" and index[key].get("unavailable")), "manifest linkage")
            index[key] = row
    require(len(index) == 112 and all(not row.get("unavailable") for row in index.values()), "inputs")
    inner, outer = plan["radiiArcsec"]
    axis = np.arange(-outer, outer + 1, plan["gridArcsec"])
    east, north = [v.ravel() for v in np.meshgrid(axis, axis)]
    keep = (np.hypot(east, north) >= inner) & (np.hypot(east, north) <= outer)
    origin = SkyCoord(*plan["target"], unit="deg", frame="icrs")
    sky = SkyCoord(east[keep] * u.arcsec, north[keep] * u.arcsec,
                   frame=origin.skyoffset_frame()).transform_to("icrs")
    rows = []
    for pair in before["pairs"]:
        refs = pair["baseline"], pair["comparison"]
        if not all(ref in stamp_index for ref in refs):
            continue
        physical, native, templates = [], [], []
        for ref in refs:
            images = []
            for kind in ("sciimg", "mskimg"):
                row = index[ref, kind]
                require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
                images.append(lib["read_image"](data / row["file"], row["sha256"]))
            val, _ = lib["sample"](*images, sky)
            zero, _ = cross(*images, sky, [(0, 0, 1.0)], lib)
            require(np.array_equal(val, zero, equal_nan=True), "identity kernel")
            physical.append(images)
            native.append(val)
            s = stamp_index[ref]
            templates.append(pinned(stamp / "stampe" / s["file"], s["sha256"]))
        shared = np.isfinite(native[0]) & np.isfinite(native[1])
        native_diff = native[1] - native[0]
        require(int(shared.sum()) == pair["nCommon"] and
                float(np.median(native_diff[shared])) == pair["comparisonMinusBaselineDn"], "intensity replay")
        diagnostics = {}
        for mode in protocol["kernels"]:
            kernels = [kernel(raw, mode, np, fits) for raw in reversed(templates)]
            conv = [cross(*images, sky, k[0], lib) for images, k in zip(physical, kernels, strict=True)]
            common_mass = np.minimum(conv[0][1], conv[1][1])
            diff = conv[1][0] - conv[0][0]
            levels = {}
            for threshold in protocol["minValidMass"]:
                common = shared & (common_mass >= threshold)
                count = int(common.sum())
                fraction = count / len(sky)
                valid = count >= plan["minimumSamples"] and fraction >= plan["minimumCommonFraction"]
                entry = dict(nCommon=count, commonFraction=fraction, meetsOriginalSupport=valid)
                if valid:
                    before_dn = float(np.median(native_diff[common]))
                    after_dn = float(np.median(diff[common]))
                    entry.update(beforeSameSupportDn=before_dn, afterDn=after_dn,
                                 convolutionChangeDn=after_dn - before_dn)
                levels[str(threshold)] = entry
            diagnostics[mode] = dict(retainedPositiveKernelFraction=[k[1] for k in kernels],
                                     medianSharedValidMass=float(np.median(common_mass[shared])),
                                     thresholds=levels)
        rows.append(dict(group=pair["group"], year=pair["year"], baseline=refs[0], comparison=refs[1],
                         nativeMedianDn=pair["comparisonMinusBaselineDn"], diagnostics=diagnostics))
    require(len(rows) == 4 and sum(r["group"] == "lunar" for r in rows) == 1, "available pair roster")
    result = dict(schema="BKL046_ZTF_M20_CROSS_CONVOLUTION_RESULT_V1", pairs=rows,
                  protocolSha256=hashlib.sha256(raw_protocol).hexdigest(),
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))