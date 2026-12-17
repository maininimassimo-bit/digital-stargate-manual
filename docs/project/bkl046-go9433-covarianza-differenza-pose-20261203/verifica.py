import ast
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


def main(root, runtime, protocol, destination):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    spec = json.loads(protocol.read_bytes())

    def pinned(path, digest):
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Pin differs: {path.name}")
        return data

    template = root / "BKL046-N11B-ACS-covarianza-ERR-ingresso-20261203" / "verifica.py"
    source = ast.parse(pinned(template, spec["templateSha256"]))
    program = next(node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    methods = {"fit_residual", "products", "read_section"}
    body = [node for node in program.body if isinstance(node, ast.FunctionDef) and node.name in methods]
    if {node.name for node in body} != methods:
        raise ValueError("Frozen detector methods differ")
    scope = {"np": np, "spec": spec}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(template), "exec"), scope)
    fit, metrics, read = (scope[name] for name in ("fit_residual", "products", "read_section"))

    reference = root / "BKL046-GO9433-covarianza-ERR-pose-20261203" / "riscontro.json"
    baseline = json.loads(pinned(reference, spec["pairedStudySha256"]))["files"]
    short_reference = {(row["visit"], row["chip"]): row for row in baseline if row["seconds"] == 10}
    archive = root / "bkl046-ngc104-go9433-repeat-v763"
    manifest = json.loads(pinned(archive / "fits-manifest.json", spec["manifestSha256"]))
    known = {row["root"]: row for row in manifest}
    size = spec["tilePixels"]
    y, x = np.mgrid[:size, :size] / size
    design = np.stack([np.ones_like(x), x - .5, y - .5], axis=-1)
    rng = np.random.default_rng(spec["seed"])
    reports = []

    for visit, pair in spec["pairs"].items():
        paths = []
        for exposure in pair:
            info = known[exposure]
            path = archive / info["file"]
            with path.open("rb") as f:
                digest = file_digest(f, "sha256").hexdigest()
            if digest != info["sha256"] or path.stat().st_size != info["bytes"]:
                raise ValueError(f"FLT pin differs: {path.name}")
            paths.append(path)
        with fits.open(paths[0], memmap=True, do_not_scale_image_data=True) as a, fits.open(
                paths[1], memmap=True, do_not_scale_image_data=True) as b:
            for hd in (a, b):
                if hd[0].header["EXPTIME"] != 340 or hd[0].header["FILTER1"].strip() != "F606W":
                    raise ValueError("FLT exposure or filter differs")
            for chip in (1, 2):
                sci, err, dq = ([hd[key, chip] for hd in (a, b)] for key in ("SCI", "ERR", "DQ"))
                if any(h.header["BUNIT"].strip().upper() != "ELECTRONS" for h in sci):
                    raise ValueError("Expected SCI in electrons")
                aw, bw = (WCS(h.header, hd).celestial for h, hd in zip(sci, (a, b), strict=True))
                for clip in spec["clipMad"]:
                    available = short_reference[(visit, chip)]["outcomes"][str(clip)]["tiles"]
                    chosen = sorted(available, key=lambda x: x["robustScatter"])[:len(available)//2]
                    cases = []
                    for row in chosen:
                        yy, xx = row["origin"]
                        location = [xx + (size-1)/2, yy + (size-1)/2]
                        sky = aw.all_pix2world([location], 0)
                        xy_b = bw.all_world2pix(sky, 0)[0]
                        displacement = float(np.linalg.norm(xy_b - location))
                        index = np.s_[yy:yy+size, xx:xx+size]
                        values, errors, flags = ([read(h, index) for h in group] for group in (sci, err, dq))
                        valid = np.logical_and.reduce([(f == 0) & np.isfinite(v) & np.isfinite(e) & (e > 0)
                                                       for v, e, f in zip(values, errors, flags, strict=True)])
                        if valid.mean() < .90:
                            continue
                        delta = values[1] - values[0]
                        combined = np.hypot(*errors)
                        control = rng.standard_normal(combined.shape) * combined
                        products = [fit(v, e, valid, clip, design) for v, e in
                                    list(zip(values, errors, strict=True)) + [(delta, combined), (control, combined)]]
                        common = np.logical_and.reduce([k for _, k, _ in products])
                        if common.mean() < .80:
                            continue
                        labels = ("first", "second", "difference", "iid")
                        cases.append(dict(origin=[yy, xx], displacementPixels=displacement,
                                          betweenExposures=float(np.corrcoef(products[0][0][common],
                                                                             products[1][0][common])[0, 1]),
                                          measurements={label: dict(metrics(z, common), robustScatter=spread)
                                                        for label, (z, _, spread) in zip(labels, products, strict=True)}))
                    if len(cases) < 20:
                        raise ValueError("Insufficient joint support")
                    def quint(values):
                        return np.quantile(values, [.1, .5, .9]).tolist()

                    per_label = {}
                    for label in labels:
                        rows = [c["measurements"][label] for c in cases]
                        per_label[label] = {key: quint([row[key] for row in rows])
                                            for key in ("apertureVarianceRatio", "robustScatter")}
                        per_label[label]["lags"] = {lag: quint([row["lags"][lag][1] for row in rows])
                                                    for lag in rows[0]["lags"]}
                    reports.append(dict(visit=visit, pair=pair, chip=chip, clip=clip, cases=cases,
                                        kept=len(cases), planned=len(chosen), summary=per_label,
                                        wcsDisplacementPixels=quint([c["displacementPixels"] for c in cases]),
                                        betweenExposures=quint([c["betweenExposures"] for c in cases])))
    result = dict(protocolSha256=sha256(protocol.read_bytes()).hexdigest(), reports=reports,
                  executedPixInsight=False, scientificClosures=0)
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
