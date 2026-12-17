"""Evaluate MUSE covariance across held spatial blocks and spectral windows."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PROTOCOL_PIN = "09c0c2a33948c86201ef4a29ae1cbbdb7e1d07b71881918e14dcef4eb6692366"

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def main(runtime, cube, protocol_path):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    raw = protocol_path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PROTOCOL_PIN, "Protocol digest mismatch")
    protocol = json.loads(raw)
    need(cube.stat().st_size == protocol["cubeBytes"], "Unexpected cube size")
    with cube.open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == protocol["cubeSha256"],
             "Unexpected cube digest")
    windows = protocol["airWindowsAngstrom"]
    widths = protocol["apertureWidths"]
    half = max(widths) // 2
    indices = {
        width: np.array([(yy + half) * (2 * half + 1) + xx + half
                         for yy in range(-(width // 2), 1 + width // 2)
                         for xx in range(-(width // 2), 1 + width // 2)])
        for width in widths
    }

    def basis(wave, variance):
        design = np.column_stack((np.ones_like(wave), wave - wave.mean()))
        return design / np.sqrt(variance[:, None])

    samples = {}
    excluded = []
    with fits.open(cube, memmap=True, lazy_load_hdus=False) as hdus:
        data, stat = hdus["DATA"], hdus["STAT"]
        need(data.shape == stat.shape, "DATA and STAT shapes differ")
        depth, height, width = data.shape
        header = data.header
        keys = ("CRVAL3", "CRPIX3", "CD3_3", "CTYPE3", "CUNIT3")
        need(all(header[key] == stat.header[key] for key in keys), "Spectral WCS differs")
        need((header["CTYPE3"], header["CUNIT3"]) == ("AWAV", "Angstrom"), "Unexpected WCS")
        wave = header["CRVAL3"] + (np.arange(depth) + 1 - header["CRPIX3"]) * header["CD3_3"]
        denominator = protocol["gridDenominator"]
        xs = {side: [n * (width - 1) // denominator for n in protocol[key]]
              for side, key in (("west", "gridXNumeratorsWestern"), ("east", "gridXNumeratorsEastern"))}
        ys = [n * (height - 1) // denominator for n in protocol["gridYNumerators"]]
        need(min(np.diff(xs["west"] + xs["east"])) > 2 * half and min(np.diff(ys)) > 2 * half,
             "Spatial aperture overlap")
        for window, (left, right) in enumerate(windows):
            channel = np.flatnonzero((wave >= left) & (wave <= right))
            need(len(channel) >= protocol["minChannels"] and np.all(np.diff(channel) == 1),
                 "Invalid window channels")
            for side, x_values in xs.items():
                sample = samples[side, window] = []
                for x in x_values:
                    for y in ys:
                        cut = (slice(channel[0], channel[-1] + 1), slice(y-half, y+half+1),
                               slice(x-half, x+half+1))
                        signal = np.asarray(data.data[cut], dtype=np.float64).reshape(len(channel), -1)
                        variance = np.asarray(stat.data[cut], dtype=np.float64).reshape(len(channel), -1)
                        valid = np.all(np.isfinite(signal) & np.isfinite(variance) & (variance > 0), axis=1)
                        if int(valid.sum()) < protocol["minChannels"]:
                            excluded.append(dict(side=side, window=window, pixel=[x, y], validChannels=int(valid.sum())))
                            continue
                        w, yv, v = wave[channel][valid], signal[valid], variance[valid]
                        residual = yv / np.sqrt(v)
                        for i in range(residual.shape[1]):
                            q, _ = np.linalg.qr(basis(w, v[:, i]), mode="reduced")
                            residual[:, i] -= q @ (q.T @ residual[:, i])
                        covariance = residual.T @ residual / (len(w) - 2)
                        sample.append((x, y, w, yv, v, covariance))

    scores = []
    folds = []
    for (held_side, held_window), held in samples.items():
        training_side = "east" if held_side == "west" else "west"
        training_window = 1 - held_window
        training = samples[training_side, training_window]
        need(len(training) >= protocol["minTrainingApertures"] and len(held) > 0, "Insufficient block coverage")
        cov = np.mean([item[-1] for item in training], axis=0)
        need(np.linalg.eigvalsh(cov).min() >= -1e-10, "Invalid pooled covariance")
        folds.append(dict(training=[training_side, training_window, len(training)],
                          held=[held_side, held_window, len(held)]))
        models = {"stat": np.eye(cov.shape[0]), "pooledDiagonal": np.diag(np.diag(cov)), "pooledSpatial": cov}
        for x, y, w, signal, variance, _ in held:
            for width, chosen in indices.items():
                var = variance[:, chosen]
                stat_sum = var.sum(axis=1)
                q, _ = np.linalg.qr(basis(w, stat_sum), mode="reduced")
                sum_signal = signal[:, chosen].sum(axis=1) / np.sqrt(stat_sum)
                residual = sum_signal - q @ (q.T @ sum_signal)
                observed = float(np.sqrt(residual @ residual / (len(w) - 2)))
                need(observed > 0, "Degenerate held observation")
                weights = np.sqrt(var / stat_sum[:, None])
                projector_diag = 1 - np.sum(q * q, axis=1)
                values = {}
                for name in protocol["models"]:
                    sub = models[name][np.ix_(chosen, chosen)]
                    projected = np.einsum("ni,ij,nj->n", weights, sub, weights)
                    ratio = float(np.sqrt(projected @ projector_diag / (len(w) - 2)) / observed)
                    values[name] = ratio - 1
                scores.append(dict(heldSide=held_side, heldWindow=held_window, pixel=[x, y],
                                   apertureWidth=width, observedRms=observed, relativeError=values))

    summary = {}
    limits = protocol["diagnosticThreshold"]
    for width in widths:
        summary[width] = {}
        for name in protocol["models"]:
            errs = np.array([item["relativeError"][name] for item in scores if item["apertureWidth"] == width])
            median, q90 = (float(value) for value in np.quantile(abs(errs), [0.5, 0.9]))
            summary[width][name] = dict(cases=len(errs), medianAbsoluteRelativeError=median,
                ninetiethPercentileAbsoluteRelativeError=q90, signedErrorRange=[float(errs.min()), float(errs.max())],
                bothDiagnosticThresholdsMet=(median <= limits["medianAbsoluteRelativeError"]
                    and q90 <= limits["ninetiethPercentileAbsoluteRelativeError"]))
    return dict(schema="BKL046_MUSE_SPATIAL_SPECTRAL_BLOCK_TRANSFER_V1", protocolSha256=PROTOCOL_PIN,
                cubeSha256=protocol["cubeSha256"], folds=folds, excluded=excluded, results=scores,
                summary=summary, independentCubeValidation=False, nativeExecutions=0, scientificClosures=0)

if __name__ == "__main__":
    runtime, cube, protocol, destination = map(Path, sys.argv[1:])
    report = main(runtime, cube, protocol)
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
