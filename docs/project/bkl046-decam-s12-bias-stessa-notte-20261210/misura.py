"""Transfer S12 flat-field models with independently measured zero maps."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-DECam-S12-Inversione-Stessa-Notte-20261210"
BASELINE = "47f6f4c2d2025ad460e821f74aad7bfccb76f2ff0944b8a701ec18914aae03fb"
DRIVER = "8544f9976da80e61083ca8f15dc8e2f207791524ec217b3e05e1783c6ad09c98"
PLAN = "fa86805f5a3f05cc160332f3534a43953b29e54eadb76e57e5663169c304f5b3"
SELECTION = "392da3480cc486de6eafcab863181d638b7c8a0f7ada0fa17e412d5fdfb9d53d"
READOUT = ("CCDNUM", "DETSEC", "DATASEC", "DATASECA", "DATASECB", "BIASSECA", "BIASSECB",
           "CCDBIN1", "CCDBIN2", "FPA", "DHEFIRM", "GAINA", "GAINB")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return raw


def section(value):
    match = re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]", value)
    if match is None:
        raise ValueError("Unexpected FITS section")
    x0, x1, y0, y1 = map(int, match.groups())
    return slice(y0 - 1, y1), slice(x0 - 1, x1)


def extract_bias(folder, np, fits):
    selected = json.loads(pinned(ROOT / "selezione.json", SELECTION))["records"]
    receipt_raw = (folder / "acquisizione.json").read_bytes()
    receipt = json.loads(receipt_raw)
    if receipt["schema"] != "BKL046_DECAM_S12_ZERO_ACQUISITION_V1" or receipt["selectionSha256"] != SELECTION:
        raise ValueError("Zero acquisition receipt differs")
    rows = receipt["records"]
    if [row["archiveMd5"] for row in rows] != [row["md5sum"] for row in selected] or len(rows) != 8:
        raise ValueError("Unexpected zero roster")
    planes, identities = {}, []
    for row in rows:
        name = row["archiveMd5"]
        if not re.fullmatch(r"[a-f0-9]{32}", name) or row["file"] != name + ".fits":
            raise ValueError("Zero frame name differs")
        path = folder / row["file"]
        with path.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError("Zero frame digest differs")
        with fits.open(path, memmap=False) as image:
            detector = image["S12"]
            primary = image[0].header
            if primary["OBSTYPE"] != "zero" or primary["EXPTIME"] != 0:
                raise ValueError("Expected a raw zero exposure")
            identities.append({key: detector.header[key] for key in READOUT})
            for amplifier in ("A", "B"):
                active = detector.data[section(detector.header["DATASEC" + amplifier])].astype(np.float32)
                overscan = detector.data[section(detector.header["BIASSEC" + amplifier])].astype(np.float32)
                if active.shape != (4096, 1024) or overscan.shape != (4096, 50):
                    raise ValueError("Bias array geometry differs")
                signal = active - np.median(overscan, axis=1, keepdims=True)
                valid = np.isfinite(signal) & (active < 30000)
                usable = valid.reshape(256, 16, 64, 16).sum(axis=(1, 3)) >= 231
                tiles = np.where(valid, signal, np.nan).reshape(256, 16, 64, 16).transpose(0, 2, 1, 3)
                values = np.full((256, 64), np.nan)
                values[usable] = np.nanmedian(tiles[usable], axis=(1, 2))
                planes[amplifier, name] = values
    return selected, planes, identities, sha256(receipt_raw).hexdigest()


def run(early, late, zeros, np, fits):
    pinned(ROOT / "PROTOCOLLO.md", PLAN)
    prior = PRIOR / "misura.py"
    pinned(prior, DRIVER)
    scope = runpy.run_path(str(prior))
    expected = json.loads(pinned(PRIOR / "riscontro.json", BASELINE))
    if scope["run"](early, late, np, fits) != expected:
        raise ValueError("Previous same-night transfer did not reproduce")
    before, a, _ = scope["extract"]("ascending", early, np, fits)
    after, b, _ = scope["extract"]("descending", late, np, fits)
    frames, flat_planes = before + after, a | b
    selected, zero_planes, identities, acquisition_sha = extract_bias(zeros, np, fits)
    for folder, sequence in ((early, before), (late, after)):
        for row in sequence:
            with fits.open(folder / (row["archiveMd5"] + ".fits"), memmap=False) as image:
                identities.append({key: image["S12"].header[key] for key in READOUT})
    distinct = {json.dumps(item, sort_keys=True) for item in identities}
    if len(distinct) != 1:
        return {"schema": "BKL046_S12_ZERO_READOUT_MISMATCH_V1", "protocolSha256": PLAN,
                "readoutIdentities": [json.loads(item) for item in sorted(distinct)],
                "acquisitionSha256": acquisition_sha, "nativeExecutions": 0, "scientificClosure": False}
    y, x = np.indices((256, 128)) * 16 + 8
    center = np.minimum.reduce([y, 4096 - y, x, 2048 - x]) >= 256
    sequences = ("ascending", "descending")
    early_mask = np.array([row["sequence"] == "ascending" for row in frames])
    results = {}

    def rms(values):
        return float(np.sqrt(np.mean(values ** 2)))

    for amp, columns in (("B", slice(0, 64)), ("A", slice(64, 128))):
        stack = np.stack([flat_planes[amp, frame["archiveMd5"]] for frame in frames])
        bias = np.stack([zero_planes[amp, row["md5sum"]] for row in selected])
        common = np.isfinite(stack).all(axis=0) & np.isfinite(bias).all(axis=0) & center[:, columns]
        if common.sum() < 0.8 * 10752:
            raise ValueError("Insufficient common support")
        height = np.array([row["amplifiers"][amp]["measuredAdu"] for row in frames])
        response = stack[:, common] - height[:, None]
        zero = bias[:, common] - np.median(bias[:, common], axis=1, keepdims=True)
        patterns, split = {}, {}
        for label in sequences:
            mask = np.array([row["sequence"] == label for row in selected])
            patterns[label] = np.median(zero[mask], axis=0)
            sides = [np.median(zero[mask & np.array([row["side"] == side for row in selected])], axis=0)
                     for side in ("before", "after")]
            split[label] = rms(sides[1] - sides[0])

        transfers = {}
        for label, train in (("ascending", early_mask), ("descending", ~early_mask)):
            test = ~train
            other = next(item for item in sequences if item != label)
            scaled = height / height[train].mean()
            column = np.column_stack((np.ones(len(frames)), scaled))
            fit, _, rank, _ = np.linalg.lstsq(column[train], response[train], rcond=None)
            if rank != 2:
                raise ValueError("Singular flat-only model")
            s = scaled[train]
            free_gain = s @ response[train] / (s @ s)
            fixed_gain = s @ (response[train] - patterns[label]) / (s @ s)
            predictions = {
                "gain": scaled[test, None] * free_gain,
                "transportedZeroAndGain": scaled[test, None] * fixed_gain + patterns[label],
                "localZeroAndGain": scaled[test, None] * fixed_gain + patterns[other],
                "flatOffsetAndGain": column[test] @ fit,
            }
            transfers[label] = {"tested": other,
                                "testArchiveIds": [row["archiveMd5"] for row, use in zip(frames, test, strict=True) if use],
                                "p95AbsoluteFractionByExposure": {key: np.quantile(
                                    np.abs(value - response[test]) / height[test, None], 0.95, axis=1
                                ).tolist() for key, value in predictions.items()}}
        results[amp] = {"centralBlocks": int(common.sum()), "transfer": transfers,
                        "zeroChangeBeforeAfterRmsAdu": split,
                        "zeroChangeAcrossSequencesRmsAdu": rms(patterns["ascending"] - patterns["descending"])}
    return {"schema": "BKL046_S12_ZERO_OFFSET_TRANSFER_V1", "protocolSha256": PLAN,
            "acquisitionSha256": acquisition_sha, "v455Reproduced": True, "flatFrames": len(frames),
            "zeroFrames": len(selected), "readout": identities[0], "results": results,
            "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("early", "late", "zeros", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    result = run(args.early, args.late, args.zeros, np, fits)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
