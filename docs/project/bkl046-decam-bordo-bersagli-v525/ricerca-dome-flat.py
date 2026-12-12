import hashlib
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
windows = {"mar": ["2021-03-01T12:00:00", "2021-03-16T12:00:00"],
           "apr": ["2021-04-09T12:00:00", "2021-04-24T12:00:00"],
           "sep": ["2021-08-29T12:00:00", "2021-09-13T12:00:00"]}
take = sys.argv[1:] == ["--acquire"]


def query(item):
    key, dates = item
    args = {"search":[["instrument","decam"], ["obs_type","dome flat"], ["proc_type","raw"],
                      ["prod_type","image"], ["dateobs_center",*dates],
                      ["ifilter","r DECam SDSS c0002 6415.0 1480.0"], ["exposure",1,11.999]],
            "outfields":["md5sum","archive_filename","dateobs_center","exposure","release_date"]}
    path = here / f"flat-bassa-posa-{key}.json"
    if take and not path.exists():
        req = urllib.request.Request("https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=100",
                                     data=json.dumps(args).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=25) as response:
            payload = response.read(1024*1024+1)
        if len(payload) > 1024*1024:
            raise ValueError("Risposta sopra limite")
        with path.open("xb") as file:
            file.write(payload)
    payload = path.read_bytes()
    result = json.loads(payload)
    if result[0]["PARAMETERS"]["json_payload"] != args or len(result) > 100:
        raise ValueError("Risposta difforme o troncata")
    for row in result[1:]:
        if not (1 <= row["exposure"] <= 11.999):
            raise ValueError("Durata difforme")
    return {"window":key, "sha256":hashlib.sha256(payload).hexdigest(),
            "interval":dates, "rawCandidates":len(result)-1}


with ThreadPoolExecutor(max_workers=3) as pool:
    rows = list(pool.map(query,windows.items()))
print(json.dumps({"schema":"BKL046_DECAM_SHORT_DOME_FLATS_CATALOGUE_V1","queries":rows,
                  "sciencePixelsRead":False,"scientificClosure":False},indent=2,sort_keys=True))
