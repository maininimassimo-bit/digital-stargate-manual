"""Freeze and retrieve the closest preceding same-night DECam zero frames."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "BKL046-DECam-S12-Bias-Fotometria-Cielo-20261210"
CATALOG_PIN = "b97d32d7c442bcd5f80107ce394798a122e14d32387f50a445c3fdf9636f3e3b"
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
        candidates = [row for row in catalogue[calendar+"-zero"]["records"]
                      if row["proposal"] == "2014A-0415" and row["dateobs_center"] < earliest and row["exposure"] == 0]
        if len(candidates) < 4:
            raise ValueError("Insufficient preceding same-night zeros")
        selected[group] = [{**item, "night": night} for item in candidates[-4:]]
    return {"schema": "BKL046_S12_SAME_NIGHT_SKY_BIAS_SELECTION_V1",
            "selectionFrozenBeforePixels": True, "catalogueSha256": CATALOG_PIN, "records": selected}


def main(destination):
    code = frozen(DRIVER, DRIVER_PIN).decode()
    edge = 'primary["OBSTYPE"] != "dome flat"'
    if code.count(edge) != 1:
        raise ValueError("Retrieval interface differs")
    api = {"__name__": "pinned_zero_retrieval", "__file__": str(DRIVER)}
    exec(compile(code.replace(edge, 'primary["OBSTYPE"] != "zero"'), str(DRIVER), "exec"), api)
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
    destination.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        acquired = {}
        for group, rows in planned["records"].items():
            acquired[group] = list(pool.map(lambda row: api["retrieve"](row, destination, fits), rows))
    api["save"](destination / "acquisizione.json", {"records": acquired, "selectionSha256": sha256(raw).hexdigest()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--acquire", type=Path)
    main(cli.parse_args().acquire)
