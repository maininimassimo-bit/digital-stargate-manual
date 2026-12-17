"""Measure the photometric sensitivity of repeated sky images to two fixed bias maps."""

import argparse
from hashlib import file_digest, sha256
from itertools import combinations
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-DECam-S12-Bias-Stessa-Notte-20261210"
BIAS_SCRIPT = "fc190a59b463ca765face958b0c11a9b74e443f954ee5560772a962c29c66209"
BIAS_REPORT = "b94744f8d06af17237e7cb44b0976013a383389e6de74ada37d8c0f2d74f2e17"
PLAN = "7e835ba120811918e73463eb241045d6bfbe04885720e79e030cd780e0050ce4"
SELECTION = "6fe562d12c00b6196cbcac9ce9220d9d3e4e4a442ffbeb85862fce453374437f"
MODELS = ("overscan", "earlyZero", "lateZero")


def pinned(file, expected):
    source = file.read_bytes()
    if sha256(source).hexdigest() != expected:
        raise ValueError(f"Fixed data differ: {file.name}")
    return source


def bias_maps(np, selected, planes, amplifier):
    rows = np.stack([planes[amplifier, row["md5sum"]] for row in selected])
    mask = np.array([row["sequence"] == "ascending" for row in selected])
    if not np.isfinite(rows).all():
        raise ValueError("Bias maps are incomplete")
    rows -= np.median(rows, axis=(1, 2), keepdims=True)
    centers_y = np.arange(256) * 16 + 7.5
    centers_x = np.arange(64) * 16 + 7.5
    models = []
    for group in (mask, ~mask):
        tile = np.median(rows[group], axis=0)
        across = np.stack([np.interp(np.arange(1024), centers_x, row) for row in tile])
        models.append(np.stack([np.interp(np.arange(4096), centers_y, column) for column in across.T], axis=1))
    return models


def measure_frame(np, detector, amplifier, section, corrections):
    active = detector.data[section(detector.header["DATASEC" + amplifier])].astype(np.float32)
    overscan = detector.data[section(detector.header["BIASSEC" + amplifier])].astype(np.float32)
    if active.shape != (4096, 1024) or overscan.shape != (4096, 50):
        raise ValueError("Unexpected S12 geometry")
    signal = active - np.median(overscan, axis=1, keepdims=True)
    dy, dx = np.mgrid[-12:13, -12:13]
    distance = dy * dy + dx * dx
    aperture = distance <= 25
    sky = (distance >= 64) & (distance <= 144)
    x_start, x_stop = (256, 1024) if amplifier == "B" else (0, 768)
    points, fluxes = [], []
    for row in range(256, 3840, 32):
        for column in range(x_start, x_stop, 32):
            tile = signal[row:row+32, column:column+32]
            i, j = np.unravel_index(tile.argmax(), tile.shape)
            y, x = row + i, column + j
            if y < 268 or y >= 3828 or x < x_start + 12 or x >= x_stop - 12:
                continue
            window = np.s_[y-12:y+13, x-12:x+13]
            pixels = signal[window]
            if not np.isfinite(pixels).all() or np.max(active[window]) >= 30000:
                continue
            background = np.median(pixels[sky])
            scatter = max(1.0, 1.4826 * np.median(np.abs(pixels[sky] - background)))
            peak = pixels[12, 12] - background
            core = pixels[11:14, 11:14] - background
            if (peak < 8 * scatter or peak < core.max()
                    or np.count_nonzero(core > 0.30 * peak) < 4):
                continue
            ring_peak = np.max(pixels[sky]) - background
            if ring_peak >= 0.6 * peak:
                continue
            base = float(np.sum(pixels[aperture] - background, dtype=np.float64))
            if base <= 2000:
                continue
            flux = [base]
            for correction in corrections:
                patched = pixels - correction[window]
                flux.append(float(np.sum(patched[aperture] - np.median(patched[sky]))))
            points.append((y, x))
            fluxes.append(flux)
    return np.asarray(points, dtype=np.int32).reshape(-1, 2), np.asarray(fluxes).reshape(-1, 3)


def match(np, left, right):
    if min(len(left), len(right)) < 12:
        raise ValueError("Insufficient independent source detections")
    differences = right[None, :, :] - left[:, None, :]
    flat = differences.reshape(-1, 2)
    bins, counts = np.unique(np.floor_divide(flat + 4, 8), axis=0, return_counts=True)
    center = bins[np.argmax(counts)] * 8
    nearby = flat[np.abs(flat - center).max(axis=1) <= 6]
    shift = np.median(nearby, axis=0)
    squared = ((differences - shift) ** 2).sum(axis=2)
    primary = np.argmin(squared, axis=1)
    reverse = np.argmin(squared, axis=0)
    matched_left = np.flatnonzero((squared[np.arange(len(left)), primary] <= 9)
                                  & (reverse[primary] == np.arange(len(left))))
    if len(matched_left) < 12:
        raise ValueError(f"Fewer than 12 verified matches ({len(matched_left)})")
    return matched_left, primary[matched_left], shift


def frame_stats(np, flux):
    rows = {}
    for label, selection in (
        ("all", flux[:, 0] > 2000),
        ("2000_to_10000", (flux[:, 0] > 2000) & (flux[:, 0] <= 10000)),
        ("above_10000", flux[:, 0] > 10000),
    ):
        selected = flux[selection]
        delta = np.abs(selected[:, 1:] / selected[:, [0]] - 1)
        rows[label] = {"sources": len(selected), "p95AbsoluteFraction": (
            dict(zip(MODELS[1:], np.quantile(delta, 0.95, axis=0).tolist(), strict=True))
            if len(selected) else None)}
    return rows


def pair_stats(np, left, right):
    left_xy, left_flux = left
    right_xy, right_flux = right
    i, j, shift = match(np, left_xy, right_xy)
    ratio = right_flux[j] / left_flux[i]
    transparency = float(np.median(ratio[:, 0]))
    residual = np.abs(ratio / transparency - 1)
    return {"matches": len(i), "shiftPixelsYX": shift.tolist(),
            "p95AbsoluteRelativeResidual": dict(zip(MODELS, np.quantile(residual, 0.95, axis=0).tolist(), strict=True))}


def main(args):
    pinned(ROOT / "PROTOCOLLO.md", PLAN)
    selected = json.loads(pinned(ROOT / "selezione.json", SELECTION))["records"]
    expected = json.loads(pinned(PRIOR / "riscontro.json", BIAS_REPORT))["readout"]
    script = PRIOR / "misura.py"
    bias = {"__name__": "pinned_bias", "__file__": str(script)}
    exec(compile(pinned(script, BIAS_SCRIPT), str(script), "exec"), bias)
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    zero_rows, planes, identities, bias_receipt = bias["extract_bias"](args.zeros, np, fits)
    if any(identity != expected for identity in identities):
        raise ValueError("Bias readout differs")
    raw = (args.sky / "acquisizione.json").read_bytes()
    receipt = json.loads(raw)
    if receipt["selectionSha256"] != SELECTION or len(receipt["records"]) != 6:
        raise ValueError("Sky receipt differs")
    results = {}
    for amplifier in ("A", "B"):
        corrections = bias_maps(np, zero_rows, planes, amplifier)
        frames = {}
        for row, record in zip(selected, receipt["records"], strict=True):
            oid = row["md5sum"]
            if record["file"] != oid + ".fits" or record["archiveMd5"] != oid:
                raise ValueError("Unexpected file in sky roster")
            path = args.sky / record["file"]
            with path.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != record["sha256"]:
                    raise ValueError("Sky FITS digest differs")
            with fits.open(path, memmap=False, disable_image_compression=True) as stored:
                if len(stored) != 2 or stored[1].verify_datasum() != 1:
                    raise ValueError("Invalid sky DATASUM")
            with fits.open(path, memmap=False) as image:
                header, detector = image[0].header, image["S12"]
                if (header["OBSTYPE"], header["EXPTIME"], header["FILTER"]) != ("object", row["exposure"], row["ifilter"]):
                    raise ValueError("Sky FITS scope differs")
                if {key: detector.header[key] for key in bias["READOUT"]} != expected:
                    raise ValueError("Sky readout differs from v456")
                frames[oid] = measure_frame(np, detector, amplifier, bias["section"], corrections)
        pairs = {}
        for sequence in ("before", "after"):
            ids = [row["md5sum"] for row in selected if row["sequence"] == sequence]
            pairs[sequence] = [{**pair_stats(np, frames[a], frames[b]), "archiveIds": [a, b]}
                               for a, b in combinations(ids, 2)]
        results[amplifier] = {"frames": {oid: frame_stats(np, flux) for oid, (_, flux) in frames.items()},
                              "pairs": pairs}
    report = {"schema": "BKL046_S12_SKY_APERTURE_BIAS_SENSITIVITY_V1", "protocolSha256": PLAN,
              "selectionSha256": SELECTION, "biasAcquisitionSha256": bias_receipt, "frames": len(selected),
              "skyAcquisitionSha256": sha256(raw).hexdigest(), "sameReadoutAsV456": True,
              "results": results, "nativeExecutions": 0, "scientificClosure": False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "zeros", "output"):
        parser.add_argument(name, type=Path)
    main(parser.parse_args())
