"""Find publicly released raw zero frames on the S12 ramp night."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen


ORIGIN = "https://astroarchive.noirlab.edu"
START = "2014-07-21T12:00:00"
END = "2014-07-22T12:00:00"
LIMIT = 500
QUERY = {"search": [["instrument", "decam"], ["obs_type", "zero"], ["proc_type", "raw"],
                    ["prod_type", "image"], ["dateobs_center", START, END]],
         "outfields": ["md5sum", "archive_filename", "dateobs_center", "obs_type", "proc_type",
                       "prod_type", "ifilter", "release_date", "exposure"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    request = Request(f"{ORIGIN}/api/adv_search/find/?rectype=file&limit={LIMIT}",
                      data=json.dumps(QUERY, sort_keys=True).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as reply:
        rows = json.loads(reply.read(2 * 1024 * 1024 + 1))
    if not isinstance(rows, list) or not rows or rows[0]["PARAMETERS"]["json_payload"] != QUERY:
        raise ValueError("Query confirmation differs")
    if len(rows) - 1 >= LIMIT:
        raise ValueError("Truncated night")
    now = datetime.now(timezone.utc).date()
    records = [{key: row[key] for key in QUERY["outfields"]} for row in rows[1:]
               if row["release_date"] and datetime.fromisoformat(row["release_date"]).date() <= now]
    if any((row["obs_type"], row["proc_type"], row["prod_type"]) !=
           ("zero", "raw", "image") for row in records):
        raise ValueError("Unexpected zero-frame metadata")
    records.sort(key=lambda row: row["dateobs_center"])
    result = {"schema": "BKL046_S12_SAME_NIGHT_ZERO_CATALOG_V1", "query": QUERY, "publicRecords": len(records),
              "returnedCount": len(rows) - 1, "records": records,
              "nonzeroExposureRecords": sum(row["exposure"] != 0 for row in records)}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({"publicRecords": len(records), "sameProgramme": sum(
        "/2014A-0415/" in row["archive_filename"] for row in records)}))


if __name__ == "__main__":
    main()
