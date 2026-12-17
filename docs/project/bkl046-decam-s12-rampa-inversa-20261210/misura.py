"""Compare ascending and descending DECam ramps with one night held out."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
SCREEN = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210"
TRANSFER = ROOT.parent / "BKL046-DECam-S12-Rampa-Trasferimento-20261210"
TRANSFER_SHA = "457569f2a9bad6c9b4838439b0c0ba2963d48e55d5fdb99df198d42d981b0364"
PLAN_SHA = "cfae277cc71b8adf162654464f8bba7744564fb6fab954e30683e4669fbbee82"
SELECTION_SHA = "cfe77942f5d9e83c861e3180837ac9d43bb85c31e750ad48eedd39f4cacb5f90"
SCREEN_SHA = "97ae0fe2ae9a7dc4f587571e60ed3561b2297b69da210f285a495bfe48827888"
DURATIONS = (1, 4, 8)


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return raw


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen experiment interface differs")
    return source.replace(old, new)


def run(descending, ascending, np, fits):
    pinned(ROOT / "PROTOCOLLO.md", PLAN_SHA)
    held_selection = ROOT / "selezione.json"
    chosen = json.loads(pinned(held_selection, SELECTION_SHA))["records"]
    asc_ids = {row["md5sum"] for row in chosen}
    planes = {}

    def retain(amp, name, valid, pixels):
        plane = np.full(valid.shape, np.nan, dtype=np.float64)
        plane[valid] = np.nanmedian(pixels[valid], axis=(1, 2))
        planes[amp, name] = plane

    driver = pinned(SCREEN / "misura.py", SCREEN_SHA).decode("utf-8")
    edge = "                    level = float(np.median(np.nanmedian(pixels[valid], axis=(1, 2))))"
    driver = replace(driver, edge, edge + "\n                    retain(amp, name, valid, pixels)")
    screen_scope = {"__name__": "screen_ascending", "__file__": str(SCREEN / "misura.py"), "retain": retain}
    exec(compile(driver, "pinned-screen", "exec"), screen_scope)
    screen_scope["SELECTION_SHA"] = SELECTION_SHA
    screen = screen_scope["measure"](ascending, held_selection, np, fits)
    pairs = screen["nights"]["2014-07-21"]["durationPairs"]
    if tuple(pair["seconds"] for pair in pairs) != DURATIONS or len(asc_ids) != 6:
        raise ValueError("Unexpected ascending sequence")
    if not all(pair["accepted"] for pair in pairs):
        return {"schema": "BKL046_S12_INVERSE_RAMP_SCREEN_FAILED_V1", "protocolSha256": PLAN_SHA,
                "screen": screen, "scientificClosure": False, "nativeExecutions": 0}
    if set(planes) != {(amp, name) for amp in ("A", "B") for name in asc_ids}:
        raise ValueError("Ascending sequence lacks measured blocks")
    new_stamps = {row["md5sum"]: datetime.fromisoformat(row["dateobs_center"]) for row in chosen}
    within_night = {}

    def extract_three(_folder, np, fits):
        rows, stamps, old_planes = original_extract(descending, np, fits)
        subset = [row for row in rows if row["seconds"] in DURATIONS]
        if len(subset) != 12:
            raise ValueError("Descending sequence lacks matched durations")
        combined = subset + screen["readouts"]
        timestamps = stamps | new_stamps
        for night in sorted({row["night"] for row in combined}):
            cohort = [row for row in combined if row["night"] == night]
            times = [timestamps[row["archiveMd5"]].timestamp() for row in cohort]
            within_night[night] = {amp: float(np.corrcoef(times, [
                row["amplifiers"][amp]["measuredAdu"] for row in cohort
            ])[0, 1]) for amp in ("A", "B")}
        return combined, timestamps, old_planes | planes

    source = pinned(TRANSFER / "misura.py", TRANSFER_SHA).decode("utf-8")
    source = replace(source,
                     'if len(labels) != 2 or any(np.count_nonzero(night == label) != 8 for label in labels):',
                     'if len(labels) != 3 or any(np.count_nonzero(night == label) != 6 for label in labels):')
    source = replace(source, "            train = night == label\n            test = ~train",
                     "            test = night == label\n            train = ~test")
    source = replace(source, '            predictions.append({"trainedOn": label, "testedOn": next(day for day in labels if day != label),',
                     '            predictions.append({"trainedOn": [day for day in labels if day != label], "testedOn": label,')
    source = replace(source, '        across = {model: rms(fits_by_night[labels[0]][model] - fits_by_night[labels[1]][model])\n'
                     '                  for model in ("offsetAndGain", "offsetGainAndTime")}',
                     '        across = {f"{first}/{second}": {model: rms(fits_by_night[first][model] - fits_by_night[second][model])\n'
                     '                  for model in ("offsetAndGain", "offsetGainAndTime")}\n'
                     '                  for i, first in enumerate(labels) for second in labels[i + 1:]}')
    scope = {"__name__": "pinned_transfer", "__file__": str(TRANSFER / "misura.py")}
    exec(compile(source, "pinned-transfer", "exec"), scope)
    original_extract = scope["extract"]
    scope["extract"] = extract_three
    scope.update(ROOT=ROOT, PLAN_SHA=PLAN_SHA)
    result = scope["evaluate"](descending, np, fits)
    result.update(schema="BKL046_S12_INVERSE_ORDER_TRANSFER_V1", ascendingScreen=screen,
                  levelTimePearsonRByNight=within_night, excludedNightIsKeyForOffsetComparisons=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("descending", "ascending", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    report = run(args.descending, args.ascending, np, fits)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
