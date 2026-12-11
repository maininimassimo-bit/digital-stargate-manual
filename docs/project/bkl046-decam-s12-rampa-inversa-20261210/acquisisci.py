"""Freeze the ascending S12 archive sequence before reading its pixels."""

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
FIRST = datetime.fromisoformat("2014-07-22T01:09:00+00:00")
LAST = datetime.fromisoformat("2014-07-22T01:20:00+00:00")
DURATIONS = (1, 4, 8)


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
        raise ValueError("Parent catalogue differs")
    rows = [item["row"] for window in json.loads(data)["windows"] for item in window["rows"]
            if item["night"] == NIGHT and "/2014A-0415/" in item["row"]["archive_filename"]
            and FIRST <= datetime.fromisoformat(item["row"]["dateobs_center"]) < LAST]
    chosen = []
    for duration in DURATIONS:
        group = sorted((row for row in rows if row["exposure"] == duration),
                       key=lambda row: row["dateobs_center"])
        if len(group) < 2:
            raise ValueError(f"Too few repeats at {duration} s")
        chosen.extend(dict(row, night=NIGHT) for row in group[:2])
    chron = sorted(chosen, key=lambda row: row["dateobs_center"])
    if [row["exposure"] for row in chron] != [1, 1, 4, 4, 8, 8] or len({
        row["md5sum"] for row in chosen
    }) != 6:
        raise ValueError("Selected sequence is not ascending")
    selection = {"schema": "BKL046_S12_ASCENDING_SELECTION_V1", "catalogSha256": tool["CATALOG_SHA"],
                 "selectionFrozenBeforePixels": True, "records": chosen}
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
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(lambda row: tool["retrieve"](row, args.acquire, fits), chosen))
    tool["save"](args.acquire / "acquisizione.json",
                 {"schema": "BKL046_DECAM_S12_RAMP_ACQUISITION_V1", "records": records,
                  "selectionSha256": sha256(raw).hexdigest()})
    print(json.dumps({"files": len(records), "bytes": sum(row["bytes"] for row in records)}))


if __name__ == "__main__":
    main()
