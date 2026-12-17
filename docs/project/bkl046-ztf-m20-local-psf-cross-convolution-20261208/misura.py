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


def terms(np, model, size, radius, minimum):
    s = np.array(model["normalizedStamp"], dtype=float).reshape(size, size)
    require(size % 2 == 1, "stamp center")
    y, x = np.indices(s.shape, dtype=int)
    x -= size // 2
    y -= size // 2
    disk = np.hypot(x, y) * model["pixelScaleArcsec"] <= radius
    finite = disk & np.isfinite(s)
    fraction = int(finite.sum()) / int(disk.sum())
    if fraction < minimum:
        return None, fraction
    kept = finite & (s > 0)
    mass = s[kept].sum()
    require(mass > 0, "positive model mass")
    return [(-int(dx), -int(dy), float(w / mass)) for dx, dy, w in
            zip(x[kept], y[kept], s[kept], strict=True)], fraction


def main(root, data, model_root, cross_root, reference, local, output):
    raw_protocol = (root / "protocollo.json").read_bytes()
    protocol = json.loads(raw_protocol)
    cfg = json.loads(pinned(reference / "protocollo.json", protocol["gaussianProtocolSha256"]))
    model = json.loads(pinned(model_root / "riscontro.json", protocol["modelSha256"]))
    require(model["holdoutCount"] == 681 and len(model["visits"]) == 56, "model scope")
    cross_code = cross_root / "misura.py"
    cross_module = dict(__name__="cross_tools")
    exec(compile(pinned(cross_code, protocol["crossCodeSha256"]), str(cross_code), "exec"), cross_module)
    cross = cross_module["cross"]
    sampler = local / "misura.py"
    lib = dict(__name__="native_sampler")
    exec(compile(pinned(sampler, cfg["samplerSha256"]), str(sampler), "exec"), lib)
    np, u, SkyCoord = (lib[x] for x in ("np", "u", "SkyCoord"))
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
        images, native, scales = [], [], []
        for ref in refs:
            exposure = []
            for kind in ("sciimg", "mskimg"):
                row = index[ref, kind]
                require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
                exposure.append(lib["read_image"](data / row["file"], row["sha256"]))
            val, _ = lib["sample"](*exposure, sky)
            zero, _ = cross(*exposure, sky, [(0, 0, 1.0)], lib)
            require(np.array_equal(val, zero, equal_nan=True), "identity kernel")
            images.append(exposure)
            native.append(val)
            scales.append(model["visits"][ref]["pixelScaleArcsec"])
        require(max(scales) / min(scales) - 1 <= protocol["maximumScaleMismatchFraction"], "pixel scales")
        shared = np.isfinite(native[0]) & np.isfinite(native[1])
        native_diff = native[1] - native[0]
        require(int(shared.sum()) == pair["nCommon"] and
                float(np.median(native_diff[shared])) == pair["comparisonMinusBaselineDn"], "intensity replay")
        diagnostics = {}
        for radius in protocol["radiiArcsec"]:
            kernels = [terms(np, model["visits"][ref], model["stampSide"], radius,
                             protocol["minimumModelPixelFraction"]) for ref in reversed(refs)]
            fractions = [k[1] for k in kernels]
            if any(k[0] is None for k in kernels):
                diagnostics[str(radius)] = dict(modelPixelFractions=fractions, thresholds={})
                continue
            conv = [cross(*exposure, sky, k[0], lib) for exposure, k in zip(images, kernels, strict=True)]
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
                    before_dn, after_dn = (float(np.median(v[common])) for v in (native_diff, diff))
                    entry.update(beforeSameSupportDn=before_dn, afterDn=after_dn,
                                 convolutionChangeDn=after_dn-before_dn)
                levels[str(threshold)] = entry
            diagnostics[str(radius)] = dict(modelPixelFractions=fractions,
                medianSharedValidMass=float(np.median(common_mass[shared])), thresholds=levels)
        rows.append(dict(group=pair["group"], year=pair["year"], baseline=refs[0], comparison=refs[1],
                         nativeMedianDn=pair["comparisonMinusBaselineDn"], diagnostics=diagnostics))
    require(len(rows) == 28, "pair roster")
    summaries = {}
    for radius in protocol["radiiArcsec"]:
        by_group = {}
        for group in ("lunar", "control"):
            by_mass = {}
            for mass in protocol["minValidMass"]:
                entries = [r["diagnostics"][str(radius)]["thresholds"].get(str(mass))
                           for r in rows if r["group"] == group]
                passed = [e for e in entries if e is not None and e["meetsOriginalSupport"]]
                by_mass[str(mass)] = dict(total=len(entries), eligible=len(passed))
                if passed:
                    by_mass[str(mass)].update(
                        beforeMedianDn=float(np.median([r["beforeSameSupportDn"] for r in passed])),
                        afterMedianDn=float(np.median([r["afterDn"] for r in passed])),
                        afterPositive=sum(r["afterDn"] > 0 for r in passed),
                        maxAbsoluteChangeDn=max(abs(r["convolutionChangeDn"]) for r in passed))
            by_group[group] = by_mass
        summaries[str(radius)] = by_group
    result = dict(schema="BKL046_M20_LOCAL_PSF_CROSS_RESULT_V1", pairs=rows, summaries=summaries,
                  protocolSha256=hashlib.sha256(raw_protocol).hexdigest(),
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))