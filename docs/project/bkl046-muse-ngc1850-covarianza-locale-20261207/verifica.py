"""Compare local and transferred covariance on identical held MUSE apertures."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

PIN = "ddce51262de1312b7924bd1cfed5db5405be987b827251e7a15b3936346e78bc"

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime, cubes, prior_root, protocol):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    plan = json.loads(checked(protocol, PIN))
    original = json.loads(checked(prior_root / "protocollo.json", plan["priorProtocolSha256"]))
    prior = json.loads(checked(prior_root / "riscontro.json", plan["priorComparisonSha256"]))
    def key(cutout, window, pixel, width):
        return (cutout, window, tuple(pixel), width)
    previous = {key(r["cutout"], r["heldWindow"] if "heldWindow" in r else r["window"],
                    r["pixel"], r["apertureWidth"]): r for r in prior["results"]}
    if len(previous) != len(prior["results"]):
        raise ValueError("Duplicate prior evaluations")

    def fit(wave, flux, variance):
        design = np.column_stack((np.ones_like(wave), wave - wave.mean())) / np.sqrt(variance[:, None])
        q, _ = np.linalg.qr(design, mode="reduced")
        whitened = flux / np.sqrt(variance)
        return whitened - q @ (q.T @ whitened), 1 - np.sum(q * q, axis=1)

    seen, abstentions, evidence = set(), [], []
    grid = original["gridNumerators"]
    denom = original["gridDenominator"]
    for entry in original["evaluationProducts"]:
        path = cubes / entry["name"]
        if path.stat().st_size != entry["bytes"]:
            raise ValueError(f"Unexpected cube size: {path.name}")
        checked(path, entry["sha256"])
        patches = defaultdict(list)
        with fits.open(path, memmap=True, lazy_load_hdus=False) as hdus:
            data, stat = hdus["DATA"], hdus["STAT"]
            if data.shape != stat.shape:
                raise ValueError("DATA/STAT shape mismatch")
            h = data.header
            keys = ("CRVAL3", "CRPIX3", "CD3_3", "CTYPE3", "CUNIT3")
            if (any(h[k] != stat.header[k] for k in keys)
                or h["CTYPE3"] != "AWAV" or h["CUNIT3"].casefold() != "angstrom"):
                raise ValueError("Unexpected DATA/STAT WCS")
            depth, ny, nx = data.shape
            wave = h["CRVAL3"] + (np.arange(depth) + 1 - h["CRPIX3"]) * h["CD3_3"]
            ys, xs = ([n * (size - 1) // denom for n in grid] for size in (ny, nx))
            if min(np.diff(xs)) < 5 or min(np.diff(ys)) < 5:
                raise ValueError("Aperture overlap")
            for window, (lo, hi) in enumerate(plan["windowsAngstrom"]):
                channels = np.flatnonzero((wave >= lo) & (wave <= hi))
                if len(channels) < plan["minChannels"] or not np.all(np.diff(channels) == 1):
                    raise ValueError("Incomplete spectral window")
                channel = slice(channels[0], channels[-1] + 1)
                for ix, x in enumerate(xs):
                    for iy, y in enumerate(ys):
                        cut = (channel, slice(y-2, y+3), slice(x-2, x+3))
                        signal = np.asarray(data.data[cut], dtype=float).reshape(len(channels), 25)
                        var = np.asarray(stat.data[cut], dtype=float).reshape(len(channels), 25)
                        valid = np.all(np.isfinite(signal) & np.isfinite(var) & (var > 0), axis=1)
                        if valid.sum() < plan["minChannels"]:
                            continue
                        w, flux, variance = wave[channels][valid], signal[valid], var[valid]
                        residual = np.column_stack([fit(w, flux[:, i], variance[:, i])[0] for i in range(25)])
                        covariance = residual.T @ residual / (len(w) - 2)
                        patches[window, (ix+iy)%2].append((x, y, w, flux, variance, covariance))

        for (window, side), held in patches.items():
            train = patches[1-window, 1-side]
            matrix = np.mean([r[-1] for r in train], axis=0) if len(train) >= plan["minTrainingApertures"] else None
            if matrix is not None and np.linalg.eigvalsh(matrix).min() < -1e-10:
                raise ValueError("Invalid local covariance")
            for x, y, w, flux, variance, _ in held:
                for size in plan["apertureWidths"]:
                    identity = key(entry["name"], window, [x, y], size)
                    old = previous[identity]
                    seen.add(identity)
                    if matrix is None:
                        abstentions.append(dict(cutout=entry["name"], window=window, pixel=[x, y],
                                                apertureWidth=size, trainingApertures=len(train)))
                        continue
                    half = size // 2
                    idx = [(yy+2)*5+xx+2 for yy in range(-half, half+1) for xx in range(-half, half+1)]
                    v = variance[:, idx]
                    summed = v.sum(axis=1)
                    residual, leverage = fit(w, flux[:, idx].sum(axis=1), summed)
                    measured = float(np.sqrt(residual @ residual / (len(w)-2)))
                    if abs(measured - old["observedRms"]) > 1e-11:
                        raise ValueError("Prior aperture RMS did not reproduce")
                    weights = np.sqrt(v / summed[:, None])
                    sub = matrix[np.ix_(idx, idx)]
                    errors = dict(stat=old["relativeError"]["stat"],
                        transferredDiagonal=old["relativeError"]["pooledDiagonal"],
                        transferredSpatial=old["relativeError"]["pooledSpatial"])
                    for name, cov in (("localDiagonal", np.diag(np.diag(sub))), ("localSpatial", sub)):
                        scale = np.einsum("ni,ij,nj->n", weights, cov, weights)
                        errors[name] = float(np.sqrt(scale @ leverage / (len(w)-2)) / measured - 1)
                    evidence.append(dict(product=entry["product"], cutout=entry["name"], window=window,
                        pixel=[x, y], apertureWidth=size, trainingApertures=len(train), relativeError=errors))
    if seen != previous.keys():
        raise ValueError("Prior evaluation roster did not reproduce")

    groups = defaultdict(list)
    for row in evidence:
        groups[row["product"], row["apertureWidth"]].append(row)
        groups["pooled", row["apertureWidth"]].append(row)
    summary = defaultdict(dict)
    for (product, width), rows in sorted(groups.items()):
        results = {}
        for name in plan["models"]:
            errs = np.abs([r["relativeError"][name] for r in rows])
            median, p90 = (float(value) for value in np.quantile(errs, [0.5, 0.9]))
            threshold = plan["diagnosticThresholds"]
            results[name] = dict(median=median, p90=p90, bothThresholdsMet=(
                median <= threshold["median"] and p90 <= threshold["p90"]))
        summary[product][width] = dict(cases=len(rows), errors=results)
    return dict(schema="BKL046_MUSE_LOCAL_NGC1850_COVARIANCE_RESULT_V1", protocolSha256=PIN,
                priorRosterReplayed=len(seen), results=evidence, abstentions=abstentions,
                summary=dict(summary), scientificClosures=0, nativeExecutions=0)

if __name__ == "__main__":
    *inputs, output = map(Path, sys.argv[1:])
    report = main(*inputs)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
