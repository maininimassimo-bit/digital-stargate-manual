import hashlib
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


def offsets(np, sigma, scales, radius):
    if sigma <= 1e-12:
        return [(0, 0, 1.0)]
    limits = np.ceil(radius * sigma / scales).astype(int)
    terms = []
    for dx in range(-limits[0], limits[0] + 1):
        for dy in range(-limits[1], limits[1] + 1):
            d2 = ((dx * scales[0]) ** 2 + (dy * scales[1]) ** 2) / sigma**2
            if d2 <= radius**2:
                terms.append((dx, dy, float(np.exp(-0.5 * d2))))
    weight = sum(w for _, _, w in terms)
    return [(dx, dy, w / weight) for dx, dy, w in terms]


def convolve(science, mask, sky, sigma, radius, lib):
    np = lib["np"]
    pixels, in_bounds = (lib[k] for k in ("pixels", "in_bounds"))
    image, _, wcs = science
    flags, _, mask_wcs = mask
    scales = np.linalg.norm(wcs.pixel_scale_matrix, axis=0) * 3600
    require(np.all((scales > 0.9) & (scales < 1.2)), "pixel scale")
    coord = np.rint(pixels(wcs, sky)).astype(int)
    eligible = np.flatnonzero(in_bounds(coord, image.shape))
    science_center = coord[:, eligible]
    float_mask = pixels(mask_wcs, wcs.pixel_to_world(*science_center))
    mask_center = np.rint(float_mask).astype(int)
    require(np.max(np.abs(float_mask - mask_center)) < .02 and np.all(
        mask_center - science_center == (mask_center - science_center)[:, :1]), "native alignment")
    weights = offsets(np, sigma, scales, radius)
    total = np.zeros(len(eligible))
    valid = np.ones(len(eligible), dtype=bool)
    for dx, dy, weight in weights:
        delta = np.array([[dx], [dy]])
        p, q = science_center + delta, mask_center + delta
        here = np.flatnonzero(in_bounds(p, image.shape) & in_bounds(q, flags.shape, margin=1))
        mx, my = q[:, here]
        v = image[p[1, here], p[0, here]]
        good = np.isfinite(v)
        for mx_offset in (-1, 0, 1):
            for my_offset in (-1, 0, 1):
                good &= flags[my + my_offset, mx + mx_offset] == 0
        at = np.zeros(len(eligible), dtype=bool)
        at[here[good]] = True
        valid &= at
        total[here[good]] += weight * v[good].astype(float)
    result = np.full(len(sky), np.nan)
    result[eligible[valid]] = total[valid]
    return result, len(weights)


def main(root, data, local, output):
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    source = local / "misura.py"
    lib = dict(__name__="native_sampler")
    exec(compile(pinned(source, protocol["samplerSha256"]), str(source), "exec"), lib)
    np, u, SkyCoord = (lib[k] for k in ("np", "u", "SkyCoord"))
    plan = json.loads(pinned(local / "protocollo.json", protocol["samplingPlanSha256"]))
    before = json.loads(pinned(data / "riscontro-finale.json", protocol["reportSha256"]))
    index = {}
    for name, digest in protocol["manifests"].items():
        manifest = json.loads(pinned(data / name, digest))
        if isinstance(manifest, dict):
            manifest = [manifest]
        for row in manifest:
            key = row["ref"], row["kind"]
            require((name == "acquisizione.json" and key not in index) or
                    (name != "acquisizione.json" and index[key].get("unavailable")), "manifest linkage")
            index[key] = row
    require(len(index) == 112 and all(not row.get("unavailable") for row in index.values()),
            "incomplete inputs")
    limit, outer = plan["radiiArcsec"]
    axis = np.arange(-outer, outer + 1, plan["gridArcsec"])
    east, north = [v.ravel() for v in np.meshgrid(axis, axis)]
    keep = (np.hypot(east, north) >= limit) & (np.hypot(east, north) <= outer)
    origin = SkyCoord(*plan["target"], unit="deg", frame="icrs")
    sky = SkyCoord(east[keep] * u.arcsec, north[keep] * u.arcsec,
                   frame=origin.skyoffset_frame()).transform_to("icrs")
    require(len(sky) == before["nSky"], "grid")
    rows = []
    for pair in before["pairs"]:
        loaded, native, seeing = [], [], []
        for ref in (pair["baseline"], pair["comparison"]):
            images = []
            for kind in ("sciimg", "mskimg"):
                row = index[ref, kind]
                require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
                images.append(lib["read_image"](data / row["file"], row["sha256"]))
            science, mask = images
            val, _ = lib["sample"](science, mask, sky)
            require(science[1]["INFOBITS"] == 0, "flags")
            loaded.append(images)
            seeing.append(float(science[1]["SEEING"]))
            native.append(val)
            zero, _ = convolve(science, mask, sky, 0.0, protocol["truncationSigma"], lib)
            require(np.array_equal(zero, val, equal_nan=True), "identity kernel")
        require(np.all(np.isfinite(seeing)) and min(seeing) > 0, "seeing")
        shared = np.isfinite(native[0]) & np.isfinite(native[1])
        diff = native[1] - native[0]
        require(int(shared.sum()) == pair["nCommon"] and
                float(np.median(diff[shared])) == pair["comparisonMinusBaselineDn"], "intensity replay")
        diagnostics = {}
        for factor in protocol["targetFactors"]:
            target = max(seeing) * factor
            out, counts, sigmas = [], [], []
            for images, width in zip(loaded, seeing, strict=True):
                sigma = float(np.sqrt(max(0.0, target**2 - width**2)) / np.sqrt(8 * np.log(2)))
                values, count = convolve(*images, sky, sigma, protocol["truncationSigma"], lib)
                out.append(values)
                sigmas.append(sigma)
                counts.append(count)
            common = shared & np.isfinite(out[0]) & np.isfinite(out[1])
            n = int(common.sum())
            eligible = n >= plan["minimumSamples"] and n / len(sky) >= plan["minimumCommonFraction"]
            row = dict(nCommon=n, commonFraction=n / len(sky), targetFwhmArcsec=target,
                       sigmaArcsec=sigmas, stencilPoints=counts, meetsOriginalSupport=eligible)
            if eligible:
                unchanged = float(np.median(diff[common]))
                smooth = float(np.median((out[1] - out[0])[common]))
                row.update(unsmoothedSameSupportDn=unchanged, smoothedDn=smooth,
                           convolutionChangeDn=smooth - unchanged,
                           supportSelectionChangeDn=unchanged - pair["comparisonMinusBaselineDn"])
            diagnostics[str(factor)] = row
        rows.append(dict(group=pair["group"], baseline=pair["baseline"], comparison=pair["comparison"],
                         year=pair["year"], seeingArcsec=seeing, scenarios=diagnostics))
    summary = {}
    for group in ("lunar", "control"):
        summary[group] = {}
        for factor in protocol["targetFactors"]:
            cohort = [r["scenarios"][str(factor)] for r in rows if r["group"] == group]
            valid = [r for r in cohort if r["meetsOriginalSupport"]]
            result = dict(eligible=len(valid), total=len(cohort))
            for metric in ("unsmoothedSameSupportDn", "smoothedDn", "convolutionChangeDn",
                           "supportSelectionChangeDn"):
                result[metric] = float(np.median([r[metric] for r in valid])) if valid else None
            result["smoothedPositive"] = sum(r["smoothedDn"] > 0 for r in valid)
            summary[group][str(factor)] = result
    result = dict(schema="BKL046_ZTF_M20_GAUSSIAN_FWHM_RESULT_V1",
                  protocolSha256=hashlib.sha256(protocol_raw).hexdigest(), pairs=rows, summary=summary,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))