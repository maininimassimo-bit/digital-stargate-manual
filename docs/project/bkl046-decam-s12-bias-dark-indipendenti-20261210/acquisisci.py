"""Freeze the same-night dark roster and retrieve only DECam S12."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
DRIVER = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210/acquisisci.py"
DRIVER_SHA = "285a426dd09ffe49ccb7278a81ba9577225dfc2c14f3ecdbfb8a52d749a6e702"
ORIGIN = "https://astroarchive.noirlab.edu"
START, END = "2014-07-21T12:00:00", "2014-07-22T12:00:00"
FIELDS = ["md5sum", "archive_filename", "dateobs_center", "obs_type", "proc_type",
          "prod_type", "ifilter", "release_date", "exposure", "proposal"]
QUERY = {"search": [["instrument", "decam"], ["proc_type", "raw"], ["prod_type", "image"],
                    ["dateobs_center", START, END]], "outfields": FIELDS}


def fetch_catalog():
    request = Request(ORIGIN + "/api/adv_search/find/?rectype=file&limit=500",
                      data=json.dumps(QUERY, sort_keys=True).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as reply:
        raw = reply.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Catalogue size exceeded")
    response = json.loads(raw)
    if response[0]["PARAMETERS"]["json_payload"] != QUERY or len(response) > 500:
        raise ValueError("Wrong or truncated catalogue")
    today = datetime.now(timezone.utc).date()
    return sorted([{key: row[key] for key in FIELDS} for row in response[1:] if row["release_date"]
                   and datetime.fromisoformat(row["release_date"]).date() <= today],
                  key=lambda row: (row["dateobs_center"], row["md5sum"]))


def select(catalog):
    rows = [row for row in catalog if (row["obs_type"], row["proc_type"], row["prod_type"],
                                      row["proposal"], row["exposure"]) == ("dark", "raw", "image", "2014A-0415", 300)
            and row["ifilter"].split()[0] == "Y"]
    before = [row for row in rows if row["dateobs_center"] < "2014-07-22T01:14:00"][-3:]
    after = [row for row in rows if row["dateobs_center"] > "2014-07-22T04:34:00"][:3]
    if len(before) != 3 or len(after) != 3 or len({row["md5sum"] for row in before + after}) != 6:
        raise ValueError("Incomplete independent dark roster")
    return [{**row, "night": "2014-07-21", "sequence": sequence}
            for sequence, group in (("ascending", before), ("descending", after)) for row in group]


def main(args):
    source = DRIVER.read_bytes()
    if sha256(source).hexdigest() != DRIVER_SHA:
        raise ValueError("Acquisition dependency differs")
    edge = 'primary["OBSTYPE"] != "dome flat"'
    source = source.decode("utf-8")
    if source.count(edge) != 1:
        raise ValueError("Unexpected acquisition interface")
    api = {"__name__": "pinned_dark_acquisition", "__file__": str(DRIVER)}
    exec(compile(source.replace(edge, 'primary["OBSTYPE"] != "dark"'), str(DRIVER), "exec"), api)
    catalogue = ROOT / "catalogo.json"
    selection = ROOT / "selezione.json"
    if not args.acquire:
        api["save"](catalogue, {"query": QUERY, "records": fetch_catalog()})

    raw = catalogue.read_bytes()
    parsed = json.loads(raw)
    if parsed["query"] != QUERY:
        raise ValueError("Catalogue query differs")
    rows = select(parsed["records"])
    planned = {"schema": "BKL046_S12_DARK_HOLDOUT_SELECTION_V1",
               "catalogueSha256": sha256(raw).hexdigest(),
               "publicSkyFrames": sum(row["obs_type"] == "object" for row in parsed["records"]),
               "records": rows}
    if not args.acquire:
        api["save"](selection, planned)
        return
    plan_raw = selection.read_bytes()
    if json.loads(plan_raw) != planned:
        raise ValueError("Frozen plan differs")
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    args.acquire.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        evidence = list(pool.map(lambda row: api["retrieve"](row, args.acquire, fits), rows))
    api["save"](args.acquire / "acquisizione.json",
                {"selectionSha256": sha256(plan_raw).hexdigest(), "records": evidence})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    main(parser.parse_args())
