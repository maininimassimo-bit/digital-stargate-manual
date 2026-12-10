"""Freeze and acquire bracketed DECam S12 zero frames."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210"
FETCH_SHA = "285a426dd09ffe49ccb7278a81ba9577225dfc2c14f3ecdbfb8a52d749a6e702"
CATALOG_SHA = "52abf014c06b33984feb90d384b8cc349e3460533a0177c171fc12f3bc2eca63"
WINDOWS = {
    "ascending": ("2014-07-22T01:14:00+00:00", "2014-07-22T01:18:00+00:00"),
    "descending": ("2014-07-22T03:42:00+00:00", "2014-07-22T04:34:00+00:00"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    args = parser.parse_args()
    driver = BASE / "acquisisci.py"
    code = driver.read_bytes()
    if sha256(code).hexdigest() != FETCH_SHA:
        raise ValueError("Frozen acquisition code differs")
    tool = runpy.run_path(str(driver))
    data = (ROOT / "catalogo-zero.json").read_bytes()
    if sha256(data).hexdigest() != CATALOG_SHA:
        raise ValueError("Frozen bias catalogue differs")
    records = [row for row in json.loads(data)["records"] if row["exposure"] == 0
               and "/2014A-0415/" in row["archive_filename"]]
    chosen = []
    for label, window in WINDOWS.items():
        start, end = map(datetime.fromisoformat, window)
        before = [row for row in records if datetime.fromisoformat(row["dateobs_center"]) < start][-2:]
        after = [row for row in records if datetime.fromisoformat(row["dateobs_center"]) > end][:2]
        if len(before) != 2 or len(after) != 2:
            raise ValueError("Bias sequence not bracketed")
        for side, pairs in (("before", before), ("after", after)):
            chosen.extend(dict(row, night="2014-07-21", sequence=label, side=side) for row in pairs)
    if len({row["md5sum"] for row in chosen}) != 8:
        raise ValueError("Duplicate bias exposure selection")
    selection = {"schema": "BKL046_S12_BRACKETED_ZERO_SELECTION_V1", "catalogSha256": CATALOG_SHA,
                 "selectionFrozenBeforePixels": True, "records": chosen}
    path = ROOT / "selezione.json"
    if args.acquire is None:
        tool["save"](path, selection)
        return
    raw = path.read_bytes()
    if json.loads(raw) != selection:
        raise ValueError("Saved bias selection differs")
    # Keep the parent's detector, filter, EXPTIME and checksum checks.
    code = code.decode("utf-8")
    edge = 'primary["OBSTYPE"] != "dome flat"'
    if code.count(edge) != 1:
        raise ValueError("Frozen acquisition interface differs")
    scope = {"__name__": "pinned_zero_retrieval", "__file__": str(driver)}
    exec(compile(code.replace(edge, 'primary["OBSTYPE"] != "zero"'), "pinned-zero-retrieval", "exec"), scope)
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    args.acquire.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        received = list(pool.map(lambda row: scope["retrieve"](row, args.acquire, fits), chosen))
    tool["save"](args.acquire / "acquisizione.json",
                 {"schema": "BKL046_DECAM_S12_ZERO_ACQUISITION_V1", "records": received,
                  "selectionSha256": sha256(raw).hexdigest()})
    print(json.dumps({"files": len(received), "bytes": sum(row["bytes"] for row in received)}))


if __name__ == "__main__":
    main()
