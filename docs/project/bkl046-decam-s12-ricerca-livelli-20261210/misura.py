"""Screen the frozen S12 ramp on the measured levels and common support."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
PLAN_SHA = "50f35273915240129802ad4fce2aa094794474944c3bbdd44bdb59b8a7615131"
SELECTION_SHA = "a068d8d737ad31f04fcdbb4fb6d7bf4c457a8660a4fe1c220cf132c3f7906f3a"


def section(value):
    match = re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]", value)
    if match is None:
        raise ValueError("Unexpected FITS section")
    x0, x1, y0, y1 = map(int, match.groups())
    return slice(y0 - 1, y1), slice(x0 - 1, x1)


def measure(data, selection, np, fits):
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PLAN_SHA:
        raise ValueError("Protocol differs")
    raw = selection.read_bytes()
    if sha256(raw).hexdigest() != SELECTION_SHA:
        raise ValueError("Selection differs")
    chosen = json.loads(raw)["records"]
    receipt_raw = (data / "acquisizione.json").read_bytes()
    receipt = json.loads(receipt_raw)
    if receipt["schema"] != "BKL046_DECAM_S12_RAMP_ACQUISITION_V1" or receipt["selectionSha256"] != SELECTION_SHA:
        raise ValueError("Acquisition receipt differs")
    records = receipt["records"]
    if [row["archiveMd5"] for row in records] != [row["md5sum"] for row in chosen]:
        raise ValueError("Acquisition roster differs")

    yb, xb = np.indices((256, 128))
    y, x = yb * 16 + 8, xb * 16 + 8
    center = np.minimum.reduce([y, 4096 - y, x, 2048 - x]) >= 256
    masks, measured = {}, []
    for row in records:
        name = row["archiveMd5"]
        if not re.fullmatch(r"[a-f0-9]{32}",name) or row["file"] != name + ".fits":
            raise ValueError("Unexpected exposure identity")
        path = data / row["file"]
        with path.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError(f"FITS differs: {name}")
        details = {}
        with fits.open(path, memmap=False) as image:
            ext, primary = image["S12"], image[0].header
            if (ext.header["DETSEC"] != "[10241:12288,18433:22528]"
                    or ext.header["CCDNUM"] != 23 or primary["EXPTIME"] != row["exposureSeconds"]):
                raise ValueError("Detector or duration changed")
            for amp, columns in (("B", slice(0, 64)), ("A", slice(64, 128))):
                local = center[:, columns]
                active = ext.data[section(ext.header["DATASEC" + amp])].astype(np.float32)
                overscan = ext.data[section(ext.header["BIASSEC" + amp])].astype(np.float32)
                if active.shape != (4096, 1024) or overscan.shape != (4096, 50):
                    raise ValueError("Amplifier geometry differs")
                signal = active - np.median(overscan, axis=1, keepdims=True)
                usable = np.isfinite(signal) & (signal > 0) & (active < 30000)
                blocks = usable.reshape(256, 16, 64, 16).sum(axis=(1, 3)) >= 231
                valid = blocks & local
                masks[amp, name] = valid
                coverage = float(valid.sum() / local.sum())
                level = None
                if coverage >= 0.8:
                    pixels = np.where(usable, signal, np.nan).reshape(256, 16, 64, 16).transpose(0, 2, 1, 3)
                    level = float(np.median(np.nanmedian(pixels[valid], axis=(1, 2))))
                details[amp] = {"coverage": coverage, "measuredAdu": level}
        measured.append({"archiveMd5": name, "night": row["night"], "seconds": row["exposureSeconds"],
                         "amplifiers": details})

    nights = {}
    for night in sorted({row["night"] for row in measured}):
        exposures = [r for r in measured if r["night"] == night]
        pairs = []
        for duration in sorted({r["seconds"] for r in exposures}):
            records_at_level = [r for r in exposures if r["seconds"] == duration]
            if len(records_at_level) != 2:
                raise ValueError("Frozen repeated-exposure roster differs")
            levels = {amp: [r["amplifiers"][amp]["measuredAdu"] for r in records_at_level]
                      for amp in ("A", "B")}
            accepted = all(value is not None for vals in levels.values() for value in vals)
            drift = {amp: (values[1] - values[0]) / (sum(values) / 2)
                     for amp, values in levels.items()} if accepted else None
            pairs.append({"seconds": duration, "accepted": accepted,
                          "records": [r["archiveMd5"] for r in records_at_level], "levelsAdu": levels,
                          "secondMinusFirstFraction": drift})
        design = {}
        accepted = [pair for pair in pairs if pair["accepted"]]
        for amp, columns in (("B", slice(0, 64)), ("A", slice(64, 128))):
            if len(accepted) < 2:
                design[amp] = None
                continue
            values = np.array([adu for pair in accepted for adu in pair["levelsAdu"][amp]])
            joint = np.logical_and.reduce([masks[amp, name] for pair in accepted for name in pair["records"]])
            normalized = values / values.mean()
            matrix = np.column_stack((np.ones(len(values)), normalized))
            design[amp] = {"levelRangeAdu": [float(values.min()), float(values.max())],
                           "jointCoverage": float(joint.sum() / center[:, columns].sum()),
                           "conditionNumber": float(np.linalg.cond(matrix)) if np.linalg.matrix_rank(matrix) == 2 else None}
        nights[night] = {"durationPairs": pairs, "design": design}
    return {"schema": "BKL046_DECAM_S12_RAMP_LEVELS_V1", "protocolSha256": PLAN_SHA,
            "selectionSha256": SELECTION_SHA, "acquisitionSha256": sha256(receipt_raw).hexdigest(),
            "observedFrames": len(measured), "readouts": measured, "nights": nights,
            "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "selection", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    result = measure(args.data, args.selection, np, fits)
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
