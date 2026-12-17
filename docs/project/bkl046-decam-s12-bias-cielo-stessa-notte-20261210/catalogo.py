"""Find public DECam zero and science images in matched observing nights."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
API = "https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=1000"
FIELDS = ["md5sum", "archive_filename", "dateobs_center", "obs_type", "proc_type",
          "prod_type", "ifilter", "release_date", "exposure", "proposal", "ra_center", "dec_center"]
NIGHTS = [(20, 21), (21, 22), (24, 25)]


def fetch(job):
    (start, end), kind = job
    query = {"search": [["instrument", "decam"], ["proc_type", "raw"], ["prod_type", "image"],
                        ["obs_type", kind], ["dateobs_center", f"2014-07-{start:02}T12:00:00",
                                            f"2014-07-{end:02}T12:00:00"]], "outfields": FIELDS}
    request = Request(API, data=json.dumps(query).encode(), headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as reply:
        raw = reply.read(4_000_001)
    response = json.loads(raw)
    if len(raw) > 4_000_000 or response[0]["PARAMETERS"]["json_payload"] != query or len(response) >= 1000:
        raise ValueError("Unexpected or truncated catalogue")
    today = datetime.now(timezone.utc).date()
    rows = sorted(({key: record[key] for key in FIELDS} for record in response[1:]
                   if record["release_date"] and datetime.fromisoformat(record["release_date"]).date() <= today),
                  key=lambda row: (row["dateobs_center"], row["md5sum"]))
    if len({item["md5sum"] for item in rows}) != len(rows):
        raise ValueError("Duplicate catalogue asset")
    return f"{start:02}-{kind}", {"query": query, "records": rows}


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        queries = dict(pool.map(fetch, [(window, kind) for window in NIGHTS for kind in ("zero", "object")]))
    with (ROOT / "catalogo.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(queries, sort_keys=True, indent=2, allow_nan=False) + "\n")
    for group, result in queries.items():
        print(group, len(result["records"]), Counter(row["proposal"] for row in result["records"]))
        for row in result["records"][:2] + result["records"][-2:]:
            print(row["dateobs_center"], row["proposal"], row["exposure"], row["ifilter"])


if __name__ == "__main__":
    main()
