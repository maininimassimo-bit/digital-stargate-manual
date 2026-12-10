import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, path.name)
    return raw


def describe(raw, plan):
    with fits.open(BytesIO(raw), memmap=False) as ff:
        image = np.array(ff[0].data, dtype=float)
        h = ff[0].header
        width, expected = float(h["FWHM"]), float(h["PIXELSUM"])
        require("pixels" in h.comments["FWHM"], "FWHM unit")
    require(image.ndim == 2 and all(n >= 17 and n % 2 for n in image.shape), "shape")
    require(np.isfinite(image).all() and np.isfinite(width) and 0 < width < 10, "stamp values")
    total = float(image.sum())
    require(abs(total - expected) < plan["minHeaderSumTolerance"] and abs(expected - 1) < 1e-6,
            "stamp normalization")
    positive = image.clip(min=0)
    positive_sum = float(positive.sum())
    loss = float(-image.clip(max=0).sum())
    y, x = np.indices(image.shape, dtype=float)
    x -= (image.shape[1] - 1) / 2
    y -= (image.shape[0] - 1) / 2
    core = np.hypot(x, y) <= plan["coreMomentRadiusPixel"]
    w = positive[core]
    cx, cy = (float(np.average(a[core], weights=w)) for a in (x, y))
    x -= cx
    y -= cy
    radius = np.hypot(x, y)
    axes = np.stack((x[core], y[core]))
    moment = (axes * w) @ axes.T / w.sum()
    eig = np.linalg.eigvalsh(moment)
    require(min(eig) > 0, "PSF second moments")
    g = np.exp(-0.5 * (radius * np.sqrt(8 * np.log(2)) / width) ** 2)
    g /= g.sum()
    tails = {}
    for r in plan["radiiPixel"]:
        outside = radius > r
        tails[str(r)] = dict(signed=float(image[outside].sum() / total),
                             positive=float(positive[outside].sum() / positive_sum),
                             gaussian=float(g[outside].sum()))
    return dict(shape=list(image.shape), centerFwhmPixels=width, signedSum=total,
                negativeFluxAbsolute=loss, centroidPixels=[cx, cy],
                coreMinorToMajorAxis=float(np.sqrt(eig[0] / eig[1])),
                outsideFraction=tails)


def summary(rows, getter):
    xs = [getter(row) for row in rows]
    return dict(min=min(xs), median=float(np.median(xs)), max=max(xs))


def main(root, output):
    raw_plan = (root / "protocollo.json").read_bytes()
    config = json.loads(raw_plan)
    archive = json.loads(pinned(root / "acquisizione.json", config["archiveIndexSha256"]))
    plan = json.loads(pinned(root / "piano.json", config["frozenPlanSha256"]))
    roster = [("lunar", p["dark"]["ref"], p["bright"]["ref"]) for p in plan["lunar"]]
    roster += [("control", p["earlier"]["ref"], p["later"]["ref"]) for p in plan["controls"]]
    visits = {ref for _, a, b in roster for ref in (a, b)}
    require(len(visits) == len(archive) == 56 and {r["ref"] for r in archive} == visits, "scope")
    rows = {}
    for row in archive:
        if row["exit"] != 0:
            continue
        name = f"ztf_{row['ref']}_000282_zr_c11_o_q2_{config['product']}"
        require(row["file"] == name and row["http"] == "200", "source identity")
        raw = pinned(root / "stampe" / name, row["sha256"])
        require(len(raw) == row["bytes"], "source length")
        rows[row["ref"]] = describe(raw, config)
    require(rows, "no readable stamps")
    diagnostics = {}
    for group in ("lunar", "control"):
        pairs = [(a, b) for g, a, b in roster if g == group]
        complete = []
        for a, b in pairs:
            if a in rows and b in rows:
                complete.append(dict(baseline=a, comparison=b,
                    deltaFwhmPixels=rows[b]["centerFwhmPixels"] - rows[a]["centerFwhmPixels"],
                    deltaPositiveFractionBeyond3=rows[b]["outsideFraction"]["3"]["positive"] -
                                                rows[a]["outsideFraction"]["3"]["positive"],
                    deltaMinorToMajor=rows[b]["coreMinorToMajorAxis"] - rows[a]["coreMinorToMajorAxis"]))
        diagnostics[group] = dict(planned=len(pairs), complete=complete)
    summaries = {
        "negativeFluxAbsolute": summary(rows.values(), lambda r: r["negativeFluxAbsolute"]),
        "minorToMajor": summary(rows.values(), lambda r: r["coreMinorToMajorAxis"]),
        "centerFwhmPixels": summary(rows.values(), lambda r: r["centerFwhmPixels"]),
        "positiveFractionBeyond3": summary(rows.values(), lambda r: r["outsideFraction"]["3"]["positive"]),
        "gaussianFractionBeyond3": summary(rows.values(), lambda r: r["outsideFraction"]["3"]["gaussian"]),
        "excessPositiveFractionBeyond3": summary(rows.values(),
            lambda r: r["outsideFraction"]["3"]["positive"] - r["outsideFraction"]["3"]["gaussian"]),
    }
    out = dict(schema="BKL046_ZTF_M20_IRSA_CENTER_PSF_RESULT_V1", planned=len(visits),
               verified=len(rows), sourceMissing=sorted(visits - rows.keys()), stamps=rows,
               protocolSha256=hashlib.sha256(raw_plan).hexdigest(),
               summaries=summaries, diagnostics=diagnostics, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(out, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))