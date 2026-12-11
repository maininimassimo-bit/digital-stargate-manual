"""Evaluate locally fitted NGC 1850 noise covariance on unused spectral bands."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

PIN = "10c003b62dc36594d2e1b69a94781b5fad1fde14a9634a98865f990fa290b229"

def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime, cubes, prior_protocol, protocol):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    plan = json.loads(checked(protocol, PIN))
    roster = json.loads(checked(prior_protocol, plan["cubeRosterSha256"]))
    train_windows = [tuple(w) for w in plan["trainWindowsAngstrom"]]
    held_windows = [tuple(w) for w in plan["heldWindowsAngstrom"]]
    windows = train_windows + held_windows
    ordered = sorted(windows)
    if any(first[1] >= second[0] for first, second in zip(ordered, ordered[1:])):
        raise ValueError("Spectral windows overlap")

    def fit(wave, flux, variance):
        design = np.column_stack((np.ones_like(wave), wave - wave.mean())) / np.sqrt(variance[:, None])
        q, _ = np.linalg.qr(design, mode="reduced")
        whitened = flux / np.sqrt(variance)
        return whitened - q @ (q.T @ whitened), 1 - np.sum(q * q, axis=1)

    index = {size: [(yy+2)*5+xx+2 for yy in range(-(size//2), size//2+1)
                    for xx in range(-(size//2), size//2+1)] for size in plan["apertureWidths"]}
    tests, exclusions, abstentions, training = [], [], [], []
    grid, denom = roster["gridNumerators"], roster["gridDenominator"]
    for entry in roster["evaluationProducts"]:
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
            for lo, hi in windows:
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
                            exclusions.append(dict(cutout=entry["name"], window=[lo, hi], pixel=[x,y],
                                                   channels=int(valid.sum()), training=(lo,hi) in train_windows))
                            continue
                        patches[(lo, hi), (ix+iy)%2].append((x, y, wave[channels][valid], signal[valid], var[valid]))

        for parity in (0, 1):
            means, counts = [], []
            for window in train_windows:
                source = patches[window, 1-parity]
                counts.append(len(source))
                if len(source) < plan["minAperturesPerTrainingWindow"]:
                    continue
                matrices = []
                for _, _, w, flux, variance in source:
                    residual = np.column_stack([fit(w, flux[:, i], variance[:, i])[0] for i in range(25)])
                    matrices.append(residual.T @ residual / (len(w) - 2))
                means.append(np.mean(matrices, axis=0))
            training.append(dict(cutout=entry["name"], heldParity=parity, trainingCounts=counts))
            if len(means) != len(train_windows):
                abstentions.append(dict(cutout=entry["name"], heldParity=parity, trainingCounts=counts,
                                        heldApertureWindows=sum(len(patches[window,parity]) for window in held_windows)))
                continue
            matrix = np.mean(means, axis=0)
            if np.linalg.eigvalsh(matrix).min() < -1e-10:
                raise ValueError("Nonpositive semidefinite covariance")
            for window in held_windows:
                for x, y, w, flux, variance in patches[window, parity]:
                    for size, chosen in index.items():
                        v = variance[:, chosen]
                        summed = v.sum(axis=1)
                        residual, leverage = fit(w, flux[:, chosen].sum(axis=1), summed)
                        observed = float(np.sqrt(residual @ residual / (len(w)-2)))
                        if observed <= 0:
                            raise ValueError("Nonpositive held RMS")
                        weights = np.sqrt(v / summed[:, None])
                        sub = matrix[np.ix_(chosen, chosen)]
                        errors = {"stat": 1 / observed - 1}
                        for name, cov in (("localDiagonal",np.diag(np.diag(sub))), ("localSpatial",sub)):
                            scale = np.einsum("ni,ij,nj->n", weights, cov, weights)
                            errors[name] = float(np.sqrt(scale @ leverage / (len(w)-2)) / observed - 1)
                        tests.append(dict(cutout=entry["name"], product=entry["product"], window=list(window),
                                          pixel=[x,y], apertureWidth=size, relativeError=errors))

    groups = defaultdict(list)
    for row in tests:
        width = row["apertureWidth"]
        band = f"{row['window'][0]}-{row['window'][1]}"
        for group in ("pooled", band, row["product"]):
            groups[group, width].append(row)
    summary = defaultdict(dict)
    for (group, width), rows in sorted(groups.items()):
        results = {}
        for name in plan["models"]:
            errs = np.abs([r["relativeError"][name] for r in rows])
            median, p90 = (float(value) for value in np.quantile(errs, [0.5, 0.9]))
            threshold = plan["diagnosticThresholds"]
            results[name] = dict(median=median, p90=p90, bothThresholdsMet=(
                median <= threshold["median"] and p90 <= threshold["p90"]))
        summary[group][width] = dict(cases=len(rows), errors=results)
    return dict(schema="BKL046_NGC1850_COVARIANCE_HELD_BANDS_RESULT_V1", protocolSha256=PIN,
                results=tests, exclusions=exclusions, abstentions=abstentions, training=training,
                summary=dict(summary), scientificClosures=0, nativeExecutions=0)

if __name__ == "__main__":
    *inputs, output = map(Path, sys.argv[1:])
    report = main(*inputs)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
