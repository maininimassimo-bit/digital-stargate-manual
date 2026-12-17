"""Reproduce the two short-exposure metadata queries used for screening."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ENDPOINT = "https://mast.stsci.edu/api/v0/invoke"


def bounded(low, high):
    return [{"min": low, "max": high}]


def search(directory, subject, criteria):
    filters = {"obs_collection": ["HST"], "filters": ["F606W"], **criteria}
    request = {"service": "Mast.Caom.Filtered", "format": "json", "pagesize": 1000, "page": 1,
               "params": {"columns": "*", "filters": [{"paramName": key, "values": value}
                                                       for key, value in filters.items()]}}
    payload = json.dumps(request, sort_keys=True, indent=2).encode()
    with (directory / f"{subject}-request.json").open("xb") as file:
        file.write(payload)
    encoded = urlencode({"request": payload}).encode("ascii")
    with urlopen(Request(ENDPOINT, encoded, headers={"User-Agent": "DigitalStarGate GO9433 archive research"}),
                 timeout=28) as response:
        raw = response.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError(f"{subject} MAST size bound")
    results = json.loads(raw)
    if (results["status"] != "COMPLETE" or results["paging"]["pagesFiltered"] > 1 or
            results["paging"]["rowsFiltered"] != len(results["data"])):
        raise ValueError(f"{subject} MAST result incomplete")
    with (directory / f"{subject}-response.json").open("xb") as file:
        file.write(raw)
    print(subject, len(results["data"]))


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    searches = {
        "programme-9453": {"proposal_id": ["9453"]},
        "sky-center": {"instrument_name": ["ACS/WFC"], "s_ra": bounded(5.35, 5.95),
                       "s_dec": bounded(-72.20, -71.96), "t_exptime": bounded(.01, 15)},
    }
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(search, directory, name, criteria) for name, criteria in searches.items()]
        for task in tasks:
            task.result()
