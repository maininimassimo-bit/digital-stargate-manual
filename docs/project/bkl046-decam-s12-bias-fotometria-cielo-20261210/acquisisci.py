"""Freeze public repeated sky exposures and download their S12 HDUs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
CONTROLS = ROOT.parent / "BKL046-DECam-S12-Bias-Dark-Indipendenti-20261210/acquisisci.py"
CONTROLS_SHA = "98bd206f944081eef9b781cc37871f4c5f1755713335e679b6f61d8e789d5d05"
ORIGINAL_SHA = "0631a2281eb4e41861fec4e15ea3679c6c369bc2affa4064d2b689ab737ec862"
WINDOW_ANCHOR = "2014-07-22T01:14:00"


def select(catalog):
    rows = [row for row in catalog if row["ifilter"].split()[0] == "r"]
    groups = []
    for label, seconds in (("before", 160), ("after", 200)):
        candidates = [row for row in rows if row["exposure"] == seconds
                      and (row["dateobs_center"] < WINDOW_ANCHOR) == (label == "before")]
        windows = []
        for index in range(len(candidates) - 2):
            triplet = candidates[index:index + 3]
            start, _, end = [datetime.fromisoformat(row["dateobs_center"]) for row in triplet]
            spread = [max(row[axis] for row in triplet) - min(row[axis] for row in triplet)
                      for axis in ("ra_center", "dec_center")]
            if (end - start).total_seconds() <= 900 and max(spread) <= 0.06:
                windows.append(triplet)
        if not windows:
            raise ValueError(f"Incomplete or nonoverlapping {label} sequence")
        chosen = windows[-1] if label == "before" else windows[0]
        groups.extend({**row, "night": row["dateobs_center"][:10], "sequence": label} for row in chosen)
    if len({row["md5sum"] for row in groups}) != 6:
        raise ValueError("Repeated exposure identity")
    return groups


def main(args):
    source = CONTROLS.read_bytes()
    if sha256(source).hexdigest() != CONTROLS_SHA:
        raise ValueError("Catalogue dependency differs")
    control = {"__name__": "pinned_dark_catalogue", "__file__": str(CONTROLS)}
    exec(compile(source, str(CONTROLS), "exec"), control)
    fields = control["FIELDS"] + ["ra_center", "dec_center"]
    query = {"search": [["instrument", "decam"], ["obs_type", "object"], ["proc_type", "raw"],
                        ["prod_type", "image"], ["proposal", "2014A-0415"],
                        ["dateobs_center", "2014-07-18T12:00:00", "2014-07-25T12:00:00"]],
             "outfields": fields}
    control.update(QUERY=query, FIELDS=fields)
    driver = control["DRIVER"]
    raw_driver = driver.read_bytes()
    if sha256(raw_driver).hexdigest() != control["DRIVER_SHA"]:
        raise ValueError("Retrieval code differs")
    edge = 'primary["OBSTYPE"] != "dome flat"'
    code = raw_driver.decode()
    if code.count(edge) != 1:
        raise ValueError("Retrieval interface differs")
    api = {"__name__": "pinned_sky_retrieval", "__file__": str(driver)}
    timeout = 'timeout=45) as reply, partial.open("xb")'
    if code.count(timeout) != 1:
        raise ValueError("Retrieval timeout interface differs")
    retrieval = code.replace(edge, 'primary["OBSTYPE"] != "object"').replace(
        timeout, 'timeout=150) as reply, partial.open("xb")',
    )
    exec(compile(retrieval, str(driver), "exec"), api)
    catalogue = ROOT / "catalogo.json"
    selection = ROOT / "selezione.json"
    if args.acquire is None and not catalogue.exists():
        api["save"](catalogue, {"query": query, "records": control["fetch_catalog"]()})
    raw = catalogue.read_bytes()
    saved = json.loads(raw)
    if saved["query"] != query:
        raise ValueError("Changed catalogue")
    planned = {"schema": "BKL046_DECAM_S12_SKY_APERTURES_SELECTION_V1",
               "catalogueSha256": sha256(raw).hexdigest(), "records": select(saved["records"])}
    if args.acquire is None:
        api["save"](selection, planned)
        return
    plan_raw = selection.read_bytes()
    if json.loads(plan_raw) != planned:
        raise ValueError("Changed selection")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    args.acquire.mkdir()
    if args.complete_files:
        original_path = ROOT / "file_intero.py"
        original_code = original_path.read_bytes()
        if sha256(original_code).hexdigest() != ORIGINAL_SHA:
            raise ValueError("Original-file verifier differs")
        original = {"__name__": "pinned_original_retrieval", "__file__": str(original_path)}
        exec(compile(original_code, str(original_path), "exec"), original)
        api["urlopen"] = lambda request, timeout: original["original_hdus"](
            request, timeout=timeout, fits=fits, scratch=args.acquire,
        )
    with ThreadPoolExecutor(max_workers=2) as pool:
        acquired = list(pool.map(lambda row: api["retrieve"](row, args.acquire, fits), planned["records"]))
    api["save"](args.acquire / "acquisizione.json",
                {"selectionSha256": sha256(plan_raw).hexdigest(), "records": acquired,
                 "originalFileMd5Verified": args.complete_files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    parser.add_argument("--complete-files", action="store_true")
    main(parser.parse_args())
