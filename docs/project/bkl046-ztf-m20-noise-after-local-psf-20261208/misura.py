import hashlib
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected.lower(), path.name)
    return raw


def load_code(path, expected):
    env = dict(__name__="noise_after_psf")
    exec(compile(pinned(path, expected), str(path), "exec"), env)
    return env


def variance(np, values, estimator):
    if estimator == "robust":
        return float((1.482602218505602 * np.median(np.abs(values - np.median(values))))**2)
    return float(np.var(values))


def main(root, data, model_root, cross_root, cross_local, reference, noise_root, local, output):
    raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(raw)
    cfg = json.loads(pinned(reference / "protocollo.json", protocol["gaussianProtocolSha256"]))
    model = json.loads(pinned(model_root / "riscontro.json", protocol["modelSha256"]))
    nc = json.loads(pinned(noise_root / "protocollo.json", protocol["nativeNoiseProtocolSha256"]))
    cross = load_code(cross_root / "misura.py", protocol["crossCodeSha256"])["cross"]
    terms = load_code(cross_local / "misura.py", protocol["localCrossCodeSha256"])["terms"]
    sample = load_code(noise_root / "misura.py", protocol["nativeNoiseCodeSha256"])["sample"]
    lib = load_code(local / "misura.py", cfg["samplerSha256"])
    np, u, SkyCoord = (lib[x] for x in ("np", "u", "SkyCoord"))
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
    inner, outer = nc["radiiArcsec"]
    axis = np.arange(-nc["gridExtentArcsec"], nc["gridExtentArcsec"] + 1, nc["gridArcsec"])
    east,north = [v.ravel() for v in np.meshgrid(axis,axis)]
    keep = (np.hypot(east,north) >= inner) & (np.hypot(east,north) <= outer)
    origin = SkyCoord(*nc["target"], unit="deg", frame="icrs")
    sky = SkyCoord(east[keep]*u.arcsec, north[keep]*u.arcsec,
                   frame=origin.skyoffset_frame()).transform_to("icrs")
    offsets = [(0,0), (1,0), (0,1), (1,1), (2,0), (0,2), (2,2)]
    corner = {1:(0,1,2,3), 2:(0,4,5,6)}
    rows = []
    for pair in before["pairs"]:
        refs = pair["baseline"], pair["comparison"]
        kernels = [terms(np, model["visits"][ref], model["stampSide"], protocol["kernelRadiusArcsec"],
                         protocol["minimumModelPixelFraction"]) for ref in reversed(refs)]
        require(all(k[0] is not None for k in kernels), "local kernel coverage")
        scale = [model["visits"][r]["pixelScaleArcsec"] for r in refs]
        require(max(scale) / min(scale) - 1 <= .005, "pixel scales")
        native, blurred, mass = [], [], []
        for ref, kernel in zip(refs, kernels, strict=True):
            images = []
            for kind in ("sciimg", "mskimg"):
                row = index[ref, kind]
                require(row["file"] == f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits", "file")
                images.append(lib["read_image"](data / row["file"], row["sha256"]))
            science = images[0]
            wcs = science[2]
            cx,cy = np.rint(lib["pixels"](wcs,sky)).astype(int)
            x, y = [np.concatenate([c + off[i] for off in offsets]) for i,c in enumerate((cx,cy))]
            coords = wcs.pixel_to_world(x, y)
            original = {step:sample(*images, sky, step, lib)[1] for step in corner}
            zero, _ = cross(*images, coords, [(0,0,1.0)], lib)
            smoothed, weights = cross(*images, coords, kernel[0], lib)
            zero, smoothed, weights = [a.reshape(len(offsets),len(sky)) for a in (zero, smoothed, weights)]
            def checker(block, points):
                a,b,c,d = block[list(points)]
                return .5 * (a-b-c+d)
            tol = 1e-10
            for step, points in corner.items():
                valid = np.isfinite(original[step])
                require(np.allclose(checker(zero, points)[valid], original[step][valid],
                                    rtol=0, atol=tol), "identity checker")
            native.append(original)
            blurred.append({step:checker(smoothed, points) for step, points in corner.items()})
            mass.append({step:np.min(weights[list(points)], axis=0) for step, points in corner.items()})
        shared = np.ones(len(sky), bool)
        for exposure in native + blurred:
            for value in exposure.values():
                shared &= np.isfinite(value)
        min_mass = np.min([value for exposure in mass for value in exposure.values()], axis=0)
        levels = {}
        for threshold in protocol["minValidMassAtEveryCorner"]:
            common = shared & (min_mass >= threshold)
            n = int(common.sum())
            fraction = n / len(sky)
            valid = n >= nc["minimumCommon"] and fraction >= nc["minimumFraction"]
            row = dict(nCommon=n, commonFraction=fraction, eligible=valid)
            if valid:
                values = {}
                for name, pair_data in (("native",native),("convolved",blurred)):
                    for estimator in ("robust","secondMoment"):
                        by_step = {str(step): variance(np,pair_data[1][step][common],estimator) -
                                   variance(np,pair_data[0][step][common],estimator) for step in corner}
                        values[f"{name}_{estimator}"] = dict(varianceDifferencesDn2=by_step,
                            contrastDn2=by_step["2"]-by_step["1"])
                row["values"] = values
            levels[str(threshold)] = row
        rows.append(dict(group=pair["group"], year=pair["year"], baseline=refs[0], comparison=refs[1],
                         thresholds=levels))
    summaries = {}
    for threshold in protocol["minValidMassAtEveryCorner"]:
        groups = {}
        for group in ("lunar","control"):
            cohort = [r["thresholds"][str(threshold)] for r in rows if r["group"] == group]
            values = [r["values"] for r in cohort if r["eligible"]]
            groups[group] = dict(total=len(cohort), eligible=len(values))
            if values:
                for name in values[0]:
                    x = [r[name]["contrastDn2"] for r in values]
                    groups[group][name] = dict(medianDn2=float(np.median(x)), positive=sum(y>0 for y in x))
        summaries[str(threshold)] = groups
    output_record = dict(schema="BKL046_M20_NOISE_AFTER_LOCAL_PSF_RESULT_V1",
        protocolSha256=hashlib.sha256(raw).hexdigest(), pairs=rows, summaries=summaries,
        nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(output_record, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))