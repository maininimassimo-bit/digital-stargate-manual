"""Freeze and retrieve the matched-filter same-night DECam dome flats."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import gettempdir
import sys


ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "BKL046-DECam-S12-Bias-Fotometria-Cielo-20261210"
CATALOG_PIN = "b813f5b31ed09b62badf38d7cf65aa9c3a6750df565da7e347f673712a8289a3"
DRIVER = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210/acquisisci.py"
DRIVER_PIN = "285a426dd09ffe49ccb7278a81ba9577225dfc2c14f3ecdbfb8a52d749a6e702"


def frozen(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def plan():
    catalogue = json.loads(frozen(ROOT / "catalogo.json", CATALOG_PIN))
    sky = json.loads(frozen(OLD / "selezione.json",
                           "6fe562d12c00b6196cbcac9ce9220d9d3e4e4a442ffbeb85862fce453374437f"))["records"]
    selected = {}
    for group, night, calendar in (("before", "2014-07-20", "20"), ("after", "2014-07-24", "24")):
        fields = [row for row in sky if row["sequence"] == group]
        earliest = min(row["dateobs_center"] for row in fields)
        candidates = [row for row in catalogue[calendar+"-dome flat"]["records"]
                      if row["proposal"] == "2014A-0415" and row["dateobs_center"] < earliest
                      and row["ifilter"] == fields[0]["ifilter"]]
        durations = sorted({row["exposure"] for row in candidates}, key=lambda value: (abs(value-5), value))
        adequate = [seconds for seconds in durations if sum(row["exposure"] == seconds for row in candidates) >= 4]
        if not adequate:
            raise ValueError("Insufficient preceding same-night flat frames")
        filtered = [row for row in candidates if row["exposure"] == adequate[0]]
        selected[group] = [{**item, "night": night} for item in filtered[-4:]]
    return {"schema": "BKL046_S12_SAME_NIGHT_SKY_FLAT_SELECTION_V1",
            "selectionFrozenBeforePixels": True, "catalogueSha256": CATALOG_PIN, "records": selected}


def main(destination, complete_files, only_group, only_ids):
    code = frozen(DRIVER, DRIVER_PIN).decode()
    edge = 'primary["OBSTYPE"] != "dome flat"'
    if code.count(edge) != 1:
        raise ValueError("Retrieval interface differs")
    api = {"__name__": "pinned_flat_retrieval", "__file__": str(DRIVER)}
    timeout = 'timeout=45) as reply, partial.open("xb")'
    if code.count(timeout) != 1:
        raise ValueError("Retrieval timeout interface differs")
    code = code.replace(timeout, 'timeout=150) as reply, partial.open("xb")')
    code = code.replace("urlopen(request, timeout=30)", "urlopen(request, timeout=60)")
    exec(compile(code, str(DRIVER), "exec"), api)
    selection = ROOT / "selezione.json"
    planned = plan()
    if destination is None:
        api["save"](selection, planned)
        return
    raw = selection.read_bytes()
    if json.loads(raw) != planned:
        raise ValueError("Frozen plan differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    known = {row["md5sum"] for rows in planned["records"].values() for row in rows}
    if only_ids and not set(only_ids) <= known:
        raise ValueError("Requested file is outside the frozen roster")
    destination.mkdir()
    if complete_files:
        original = OLD / "file_intero.py"
        dependency = {"__name__": "pinned_original", "__file__": str(original)}
        original_code = frozen(original, "0631a2281eb4e41861fec4e15ea3679c6c369bc2affa4064d2b689ab737ec862")
        exec(compile(original_code, str(original), "exec"), dependency)
        dependency["LIMIT"] = 900_000_000
        api["urlopen"] = lambda request, timeout: dependency["original_hdus"](
            request, timeout=timeout, fits=fits, scratch=Path(gettempdir()))
    with ThreadPoolExecutor(max_workers=4) as pool:
        acquired = {}
        for group, rows in planned["records"].items():
            if only_group is not None and group != only_group:
                continue
            rows = [row for row in rows if not only_ids or row["md5sum"] in only_ids]
            acquired[group] = list(pool.map(lambda row: api["retrieve"](row, destination, fits), rows))
    api["save"](destination / "acquisizione.json", {"records": acquired, "selectionSha256": sha256(raw).hexdigest(),
                                                   "originalFileMd5Verified": complete_files})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--acquire", type=Path)
    cli.add_argument("--complete-files", action="store_true")
    cli.add_argument("--group", choices=("before", "after"))
    cli.add_argument("--only", action="append")
    args = cli.parse_args()
    main(args.acquire, args.complete_files, args.group, args.only)
