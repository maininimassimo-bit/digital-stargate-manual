import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
url = plan["source"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def acquire(item):
    label, dates = item
    query = {
        "search": [["instrument", "decam"], ["obs_type", "dome flat"], ["proc_type", "raw"],
                   ["prod_type", "image"], ["dateobs_center", *dates],
                   ["ifilter", "r DECam SDSS c0002 6415.0 1480.0"]],
        "outfields": ["md5sum", "archive_filename", "dateobs_center", "obs_type",
                      "proc_type", "prod_type", "ifilter", "release_date", "exposure"],
    }
    encoded = json.dumps(query, sort_keys=True).encode()
    request = urllib.request.Request(url, data=encoded, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        raw = reply.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError(f"{label}: risposta sopra limite")
    results = json.loads(raw)
    if not results or "HEADER" not in results[0] or len(results) - 1 >= 250:
        raise ValueError(f"{label}: catalogo mancante o troncato")
    for suffix, data in (("request", encoded), ("reply", raw)):
        with (here / f"{label}.{suffix}.json").open("xb") as file:
            file.write(data)


if sys.argv[1:] == ["--acquire"]:
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(acquire, plan["windows"].items()))

report = {}
for label in sorted(plan["windows"]):
    raw = (here / f"{label}.reply.json").read_bytes()
    query_bytes = (here / f"{label}.request.json").read_bytes()
    query = json.loads(query_bytes)
    response = json.loads(raw)
    if response[0]["PARAMETERS"]["json_payload"] != query:
        raise ValueError("Identita della richiesta difforme")
    by_md5 = {}
    for row in response[1:]:
        when = row["dateobs_center"]
        if not (plan["windows"][label][0] <= when <= plan["windows"][label][1]):
            raise ValueError("Data fuori intervallo")
        if (row["obs_type"], row["proc_type"], row["prod_type"]) != ("dome flat", "raw", "image"):
            raise ValueError("Prodotto fuori perimetro")
        if row["release_date"] and str(row["release_date"])[:10] <= plan["releasedBy"]:
            identifier = row["md5sum"]
            if not re.fullmatch(r"[a-f0-9]{32}", identifier):
                raise ValueError("Impronta sorgente difforme")
            by_md5[identifier] = row
    if len(by_md5) == 1:
        selected = []
    else:
        ordered = sorted(by_md5.values(), key=lambda row: (row["dateobs_center"], row["md5sum"]))
        selected = [ordered[0], ordered[-1]] if ordered else []
    report[label] = {"requestSha256": sha(query_bytes), "replySha256": sha(raw),
                     "rows": len(response) - 1, "publicRaw": len(by_md5),
                     "countsByExposureSeconds": Counter(str(row["exposure"]) for row in by_md5.values()),
                     "selected": selected}
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha(plan_bytes),
                  "windows": report, "fitsDownloaded": False, "scientificClosure": False},
                 indent=2, sort_keys=True))
