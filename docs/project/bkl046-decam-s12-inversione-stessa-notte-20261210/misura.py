"""Verify transfer across opposite-direction ramps during the same night."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
EARLY = ROOT.parent / "BKL046-DECam-S12-Rampa-Inversa-20261210"
BASE = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210"
DRIVER_SHA = "97ae0fe2ae9a7dc4f587571e60ed3561b2297b69da210f285a495bfe48827888"
BASELINE_SHA = "7e910407dc89779d41aac262b27652d9f98688ac7da9432176847fae853050ec"
PLAN_SHA = "cc3cd303f9d9437cbeb5348f361dc0c077e9950559f9f52cac2318e3c48235ab"
SELECTIONS = {
    "ascending": (EARLY / "selezione.json", "cfe77942f5d9e83c861e3180837ac9d43bb85c31e750ad48eedd39f4cacb5f90"),
    "descending": (ROOT / "selezione.json", "0840e24e6de50e480585aa611787b35e3625d8828c74bb6fd7c4e066a81d2501"),
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return raw


def extract(label, folder, np, fits):
    planes = {}

    def retain(amp, name, valid, pixels):
        plane = np.full(valid.shape, np.nan, dtype=np.float64)
        plane[valid] = np.nanmedian(pixels[valid], axis=(1, 2))
        planes[amp, name] = plane

    code = pinned(BASE / "misura.py", DRIVER_SHA).decode("utf-8")
    hook = "                    level = float(np.median(np.nanmedian(pixels[valid], axis=(1, 2))))"
    if code.count(hook) != 1:
        raise ValueError("Frozen screening boundary differs")
    scope = {"__name__": "pinned_screen", "__file__": str(BASE / "misura.py"), "retain": retain}
    exec(compile(code.replace(hook, hook + "\n                    retain(amp, name, valid, pixels)"),
                 "pinned-screen", "exec"), scope)
    selection, pin = SELECTIONS[label]
    chosen = json.loads(pinned(selection, pin))["records"]
    scope["SELECTION_SHA"] = pin
    result = scope["measure"](folder, selection, np, fits)
    receipt_raw = (folder / "acquisizione.json").read_bytes()
    if sha256(receipt_raw).hexdigest() != result["acquisitionSha256"]:
        raise ValueError("Acquisition receipt changed")
    receipt_by_id = {row["archiveMd5"]: row for row in json.loads(receipt_raw)["records"]}
    times = {row["md5sum"]: row["dateobs_center"] for row in chosen}
    rows = []
    for row in result["readouts"]:
        if row["seconds"] in (4, 8):
            name = row["archiveMd5"]
            rows.append(dict(row, sequence=label, archiveTime=times[name],
                             header=receipt_by_id[name]["headerFlags"],
                             geometry=receipt_by_id[name]["geometry"]))
    expected_order = [4, 4, 8, 8] if label == "ascending" else [8, 8, 4, 4]
    if [row["seconds"] for row in sorted(rows, key=lambda row: row["archiveTime"])] != expected_order:
        raise ValueError("Frozen order not observed")
    return rows, planes, result


def run(early, late, np, fits):
    pinned(ROOT / "PROTOCOLLO.md", PLAN_SHA)
    old_rows, old_planes, old_screen = extract("ascending", early, np, fits)
    new_rows, new_planes, new_screen = extract("descending", late, np, fits)
    previous = json.loads(pinned(EARLY / "riscontro.json", BASELINE_SHA))
    if old_screen != previous["ascendingScreen"]:
        raise ValueError("Frozen ascending control did not reproduce")
    rows = old_rows + new_rows
    planes = old_planes | new_planes
    if len({json.dumps(row["geometry"], sort_keys=True) for row in rows}) != 1:
        raise ValueError("Cannot compare different detector geometries")
    azimuth = [row["header"]["DOMEAZ"] for row in rows]
    span = float(np.ptp(azimuth)) if all(isinstance(value, (int, float)) for value in azimuth) else None
    conditions = {"domeAzimuthSpanDegrees": span, "azimuthWithin0p1Degrees": span is not None and span <= 0.1}
    expected = {(amp, row["archiveMd5"]) for row in rows for amp in ("A", "B")}
    if not expected <= planes.keys():
        return {"schema": "BKL046_S12_SAME_NIGHT_ORDER_SCREEN_FAILED_V1", "protocolSha256": PLAN_SHA,
                "readouts": rows, "comparisonConditions": conditions, "nativeExecutions": 0, "scientificClosure": False}
    earlier = np.array([row["sequence"] == "ascending" for row in rows])
    times = np.array([datetime.fromisoformat(row["archiveTime"]).timestamp() for row in rows])
    global_time = (times - times.mean()) / np.ptp(times)
    relative_time = np.empty_like(global_time)
    for subset in (earlier, ~earlier):
        stamps = times[subset]
        relative_time[subset] = (stamps - stamps.mean()) / np.ptp(stamps)

    by_amp = {}
    for amp in ("A", "B"):
        levels = np.array([row["amplifiers"][amp]["measuredAdu"] for row in rows])
        blocks = np.stack([planes[amp, row["archiveMd5"]] for row in rows])
        common = np.isfinite(blocks).all(axis=0)
        if common.sum() < 0.8 * 10752:
            raise ValueError("Insufficient common support")
        observed = blocks[:, common] - levels[:, None]
        pooled = levels / levels.mean()
        matrix = np.column_stack((np.ones(len(rows)), pooled))
        pooled_conditions = {"offsetGain": float(np.linalg.cond(matrix))}
        pooled_correlations = {}
        for label, variable in (("absoluteTime", global_time), ("withinSequenceTime", relative_time)):
            pooled_conditions[label] = float(np.linalg.cond(np.column_stack((matrix, variable))))
            pooled_correlations[label] = float(np.corrcoef(variable, levels)[0, 1])
        transfer = {}
        for label, train in (("ascending", earlier), ("descending", ~earlier)):
            test = ~train
            gain = levels / levels[train].mean()
            columns = np.column_stack((np.ones(len(rows)), gain))
            models = {"constant": np.zeros_like(observed[test])}
            for name, terms in (("gain", columns[:, 1:]), ("offsetGain", columns)):
                beta, _, rank, _ = np.linalg.lstsq(terms[train], observed[train], rcond=None)
                if rank != terms.shape[1]:
                    raise ValueError("Singular sequence model")
                models[name] = terms[test] @ beta
            transfer[label] = {
                "testArchiveIds": [row["archiveMd5"] for row, use in zip(rows, test, strict=True) if use],
                "levelTimePearsonR": float(np.corrcoef(times[train], levels[train])[0, 1]),
                "p95AbsoluteFractionByExposure": {key: np.quantile(
                    np.abs(value - observed[test]) / levels[test, None], 0.95, axis=1
                ).tolist() for key, value in models.items()},
            }
        by_amp[amp] = {"centralBlocks": int(common.sum()), "transfer": transfer,
                       "pooledConditionNumber": pooled_conditions, "pooledLevelTimePearsonR": pooled_correlations}
    return {"schema": "BKL046_S12_SAME_NIGHT_ORDER_TRANSFER_V1", "protocolSha256": PLAN_SHA,
            "readouts": rows, "comparisonConditions": conditions, "frames": len(rows), "results": by_amp,
            "acquisitionSha256": {"ascending": old_screen["acquisitionSha256"],
                                  "descending": new_screen["acquisitionSha256"]},
            "firstToLastSeconds": float(np.ptp(times)), "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("early", "late", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    report = run(args.early, args.late, np, fits)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
