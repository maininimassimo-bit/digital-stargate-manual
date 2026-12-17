"""Freeze the late descending sequence from the same NOIRLab programme."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210"
FETCH_SHA = "285a426dd09ffe49ccb7278a81ba9577225dfc2c14f3ecdbfb8a52d749a6e702"
NIGHT = "2014-07-21"
WINDOWS = {8: ("03:40:00", "03:47:00"), 4: ("04:32:00", "04:36:00")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    args = parser.parse_args()
    driver = PRIOR / "acquisisci.py"
    if sha256(driver.read_bytes()).hexdigest() != FETCH_SHA:
        raise ValueError("Frozen acquisition code differs")
    tool = runpy.run_path(str(driver))
    data = (PRIOR / "catalogo.json").read_bytes()
    if sha256(data).hexdigest() != tool["CATALOG_SHA"]:
        raise ValueError("Frozen catalogue differs")
    rows = [item["row"] for window in json.loads(data)["windows"] for item in window["rows"]
            if item["night"] == NIGHT and "/2014A-0415/" in item["row"]["archive_filename"]]
    chosen = []
    for duration, window in WINDOWS.items():
        start, end = [datetime.fromisoformat(f"2014-07-22T{time}+00:00") for time in window]
        group = sorted((row for row in rows if row["exposure"] == duration
                        and start <= datetime.fromisoformat(row["dateobs_center"]) < end),
                       key=lambda row: row["dateobs_center"])
        if len(group) < 2:
            raise ValueError(f"Too few archived repeats at {duration} s")
        chosen.extend(dict(row, night=NIGHT) for row in group[:2])
    chron = sorted(chosen, key=lambda row: row["dateobs_center"])
    if [row["exposure"] for row in chron] != [8, 8, 4, 4] or len({
        row["md5sum"] for row in chosen
    }) != 4:
        raise ValueError("Selected sequence is not descending")
    selection = {"schema": "BKL046_S12_SAME_NIGHT_DESCENDING_SELECTION_V1",
                 "catalogSha256": tool["CATALOG_SHA"], "selectionFrozenBeforePixels": True, "records": chosen}
    path = ROOT / "selezione.json"
    if args.acquire is None:
        tool["save"](path, selection)
        return
    raw = path.read_bytes()
    if json.loads(raw) != selection:
        raise ValueError("Saved selection differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    args.acquire.mkdir()
    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(lambda row: tool["retrieve"](row, args.acquire, fits), chosen))
    tool["save"](args.acquire / "acquisizione.json",
                 {"schema": "BKL046_DECAM_S12_RAMP_ACQUISITION_V1", "records": records,
                  "selectionSha256": sha256(raw).hexdigest()})
    print(json.dumps({"files": len(records), "bytes": sum(row["bytes"] for row in records)}))


if __name__ == "__main__":
    main()
