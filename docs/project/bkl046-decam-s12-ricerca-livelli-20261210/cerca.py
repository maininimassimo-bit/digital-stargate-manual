"""Find publicly released raw DECam r dome flats with multiple durations."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


ORIGIN = "https://astroarchive.noirlab.edu"
LIMIT = 1500
BAND = "r DECam SDSS c0002 6415.0 1480.0"
WINDOWS = (
    ("2014-07-08", "2014-07-22"),
    ("2021-08-29", "2021-09-12"),
    ("2021-10-24", "2021-11-07"),
    ("2021-12-01", "2021-12-15"),
    ("2023-08-26", "2023-09-09"),
)
FIELDS = ["md5sum", "archive_filename", "dateobs_center", "obs_type", "proc_type",
          "prod_type", "ifilter", "release_date", "exposure"]


def fetch(window):
    start, end = window
    constraints = [["instrument", "decam"], ["obs_type", "dome flat"], ["proc_type", "raw"],
                   ["prod_type", "image"], ["dateobs_center", start + "T12:00:00", end + "T12:00:00"],
                   ["ifilter", BAND]]
    query = {"search": constraints, "outfields": FIELDS}
    request = Request(f"{ORIGIN}/api/adv_search/find/?rectype=file&limit={LIMIT}",
                      data=json.dumps(query, sort_keys=True).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as reply:
        rows = json.loads(reply.read(4 * 1024 * 1024 + 1))
    if not isinstance(rows, list) or not rows or rows[0]["PARAMETERS"]["json_payload"] != query:
        raise ValueError(f"Query confirmation differs for {start}")
    if len(rows) - 1 >= LIMIT:
        raise ValueError(f"Truncated date window {start}")
    records = []
    now = datetime.now(timezone.utc).date()
    for row in rows[1:]:
        if (row["obs_type"], row["proc_type"], row["prod_type"], row["ifilter"]) != (
            "dome flat", "raw", "image", BAND
        ) or not re.fullmatch(r"[a-f0-9]{32}", row["md5sum"]):
            raise ValueError("Unexpected archive row")
        observed = datetime.fromisoformat(row["dateobs_center"])
        if (row["exposure"] is None or row["exposure"] <= 0 or row["release_date"] is None
                or datetime.fromisoformat(row["release_date"]).date() > now):
            continue
        # Group observations in the UTC interval starting at noon.
        night = (observed - timedelta(hours=12)).date().isoformat()
        records.append(dict(row={key: row[key] for key in FIELDS}, night=night))
    return {"start": start, "end": end, "query": query, "returned": len(rows) - 1,
            "public": len(records), "rows": records}


def summarize(windows):
    nights = defaultdict(lambda: defaultdict(list))
    ids = set()
    for window in windows:
        for item in window["rows"]:
            row = item["row"]
            if row["md5sum"] in ids:
                raise ValueError("Archive row matched more than once")
            ids.add(row["md5sum"])
            nights[item["night"]][row["exposure"]].append(row)
    mixed = []
    for night, groups in sorted(nights.items()):
        if len(groups) < 2:
            continue
        durations = sorted(groups)
        # Same-night exposure span is an archive selector, not measured ADU.
        extremes = [sorted(groups[duration], key=lambda row: row["dateobs_center"])
                    for duration in (durations[0], durations[-1])]
        mixed.append({"night": night, "countsByExposureSeconds": {str(k): len(v) for k, v in groups.items()},
                      "longShortRatio": durations[-1] / durations[0], "extremeRecords": extremes})
    return {"schema": "BKL046_DECAM_S12_PUBLIC_DURATION_SEARCH_V1", "publicRecords": len(ids),
            "nightCount": len(nights), "mixedDurationNights": mixed, "windows": windows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as pool:
        result = summarize(list(pool.map(fetch, WINDOWS)))
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "windows"}))


if __name__ == "__main__":
    main()
