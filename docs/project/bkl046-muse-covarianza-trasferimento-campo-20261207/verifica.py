"""Freeze covariance on 30 Dor and test independent NGC 1850 products."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

PIN = "4c82389d36ea423fb37b233e18749826ef59cc53a90a4b8b1ede5c6f9524fae9"
DRIVER_PIN = "774d9becaf223295840e99b74073c09d25f3cb1cff1a87474af967bacb2a505c"

def read(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime, sources, training_cube, test_root, protocol):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    plan = json.loads(read(protocol, PIN))
    training_protocol = sources / "protocollo.json"
    frozen = json.loads(read(training_protocol, plan["trainingProtocolSha256"]))
    model = {}

    def capture(samples):
        for window in (0, 1):
            values = [item[-1] for (_, band), group in samples.items() if band == window for item in group]
            if len(values) != 72:
                raise ValueError("Unexpected 30 Dor training aperture roster")
            pooled = np.mean(values, axis=0)
            model[window] = {"stat": np.eye(25), "pooledDiagonal": np.diag(np.diag(pooled)),
                             "pooledSpatial": pooled}

    source = read(sources / "verifica.py", DRIVER_PIN).decode("ascii")
    boundary = "    scores = []"
    if source.count(boundary) != 1:
        raise ValueError("Training driver interface differs")
    namespace = {"__name__": "frozen_30dor", "capture": capture}
    exec(compile(source.replace(boundary, "    capture(samples)\n" + boundary),
                 "30dor-training-driver", "exec"), namespace)
    baseline = namespace["main"](runtime, training_cube, training_protocol)
    if len(model) != 2 or len(baseline["results"]) != 432:
        raise ValueError("Training baseline could not be reproduced")

    scores, excluded = [], []
    grid = plan["gridNumerators"]
    denom = plan["gridDenominator"]
    windows = frozen["airWindowsAngstrom"]
    widths = frozen["apertureWidths"]
    chosen = {size: np.array([(yy + 2) * 5 + xx + 2
                              for yy in range(-(size // 2), 1 + size // 2)
                              for xx in range(-(size // 2), 1 + size // 2)]) for size in widths}

    for product in plan["evaluationProducts"]:
        path = test_root / product["name"]
        if path.stat().st_size != product["bytes"]:
            raise ValueError("Evaluation cube size differs")
        read(path, product["sha256"])
        with fits.open(path, memmap=True, lazy_load_hdus=False) as hdus:
            data, stat = hdus["DATA"], hdus["STAT"]
            if data.shape != stat.shape:
                raise ValueError("DATA/STAT shape mismatch")
            header = data.header
            keys = ("CRVAL3", "CRPIX3", "CD3_3", "CTYPE3", "CUNIT3")
            if (any(header[key] != stat.header[key] for key in keys)
                or header["CTYPE3"] != "AWAV" or header["CUNIT3"].casefold() != "angstrom"):
                raise ValueError("DATA/STAT spectral WCS mismatch")
            depth, ny, nx = data.shape
            wave = header["CRVAL3"] + (np.arange(depth) + 1 - header["CRPIX3"]) * header["CD3_3"]
            ys, xs = ([n * (size - 1) // denom for n in grid] for size in (ny, nx))
            if min(np.diff(xs)) < 5 or min(np.diff(ys)) < 5:
                raise ValueError("Evaluation apertures overlap")
            for number, (lo, hi) in enumerate(windows):
                channel = np.flatnonzero((wave >= lo) & (wave <= hi))
                if len(channel) < frozen["minChannels"] or not np.all(np.diff(channel) == 1):
                    raise ValueError("Evaluation spectral coverage differs")
                retained = 0
                for x in xs:
                    for y in ys:
                        key = dict(cutout=product["name"], product=product["product"], window=number, pixel=[x, y])
                        cut = (slice(channel[0], channel[-1] + 1), slice(y-2, y+3), slice(x-2, x+3))
                        signal = np.asarray(data.data[cut], dtype=float).reshape(len(channel), 25)
                        var = np.asarray(stat.data[cut], dtype=float).reshape(len(channel), 25)
                        valid = np.all(np.isfinite(signal) & np.isfinite(var) & (var > 0), axis=1)
                        if valid.sum() < frozen["minChannels"]:
                            excluded.append(dict(**key, channels=int(valid.sum())))
                            continue
                        retained += 1
                        w = wave[channel][valid]
                        for size in widths:
                            subset = chosen[size]
                            variances = var[valid][:, subset]
                            summed = variances.sum(axis=1)
                            design = np.column_stack((np.ones_like(w), w - w.mean())) / np.sqrt(summed[:, None])
                            q, _ = np.linalg.qr(design, mode="reduced")
                            observed = signal[valid][:, subset].sum(axis=1) / np.sqrt(summed)
                            residual = observed - q @ (q.T @ observed)
                            empirical = float(np.sqrt(residual @ residual / (len(w) - 2)))
                            if empirical <= 0:
                                raise ValueError("Nonpositive evaluation RMS")
                            weights = np.sqrt(variances / summed[:, None])
                            leverage = 1 - np.sum(q * q, axis=1)
                            estimates = {}
                            for name, cov in model[1-number].items():
                                projected = np.einsum("ni,ij,nj->n", weights, cov[np.ix_(subset, subset)], weights)
                                estimates[name] = float(np.sqrt(projected @ leverage / (len(w) - 2))/empirical - 1)
                            scores.append(dict(**key, apertureWidth=size, observedRms=empirical, relativeError=estimates))
                if retained < plan["minimumAperturesPerCutoutAndWindow"]:
                    raise ValueError(f"Insufficient valid aperture coverage: {product['name']} window {number}")

    groups = defaultdict(list)
    for row in scores:
        groups[row["product"]].append(row)
        groups["pooled"].append(row)
    summary = {}
    limits = frozen["diagnosticThreshold"]
    for product, group in sorted(groups.items()):
        summary[product] = {}
        for size in widths:
            results = {}
            for name in frozen["models"]:
                errors = np.array([r["relativeError"][name] for r in group if r["apertureWidth"] == size])
                median, p90 = (float(value) for value in np.quantile(abs(errors), [0.5, 0.9]))
                results[name] = dict(cases=len(errors), medianAbsoluteRelativeError=median,
                    p90AbsoluteRelativeError=p90,
                    bothThresholdsMet=(median <= limits["medianAbsoluteRelativeError"]
                        and p90 <= limits["ninetiethPercentileAbsoluteRelativeError"]))
            summary[product][size] = results
    return dict(schema="BKL046_MUSE_CROSS_FIELD_COVARIANCE_RESULT_V1", protocolSha256=PIN,
                trainingDriverSha256=DRIVER_PIN, trainingAperturesPerWindow=72,
                evaluationCutouts=len(plan["evaluationProducts"]), evaluationProducts=len(groups)-1,
                excluded=excluded, results=scores, summary=summary, nativeExecutions=0, scientificClosures=0)

if __name__ == "__main__":
    *inputs, output = map(Path, sys.argv[1:])
    result = main(*inputs)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
