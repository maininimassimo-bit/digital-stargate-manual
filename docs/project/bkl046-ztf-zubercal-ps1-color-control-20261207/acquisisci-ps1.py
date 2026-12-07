"""Retrieve the public PS1 DR2 colors on the two frozen ZTF sky footprints."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

ENDPOINT = "https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean.csv"
REGIONS = {"Orion": (83.6905, -3.2326, .48), "M20": (269.8417, -24.6848, .23)}
COLUMNS = ("objID", "raMean", "decMean", "nDetections", "ng", "nr", "gMeanPSFMag",
           "rMeanPSFMag", "gMeanPSFMagErr", "rMeanPSFMagErr")
MAXIMUM = 50000


def acquire(root, item):
    field, (ra, dec, radius) = item
    url = ENDPOINT + "?" + urlencode({
        "ra": ra, "dec": dec, "radius": radius, "pagesize": MAXIMUM,
        "columns": "[" + ",".join(COLUMNS) + "]", "nDetections.gte": 2,
        "rMeanPSFMag.gte": 13, "rMeanPSFMag.lte": 20,
    })
    result = subprocess.run(
        ["curl.exe", "--fail", "--silent", "--show-error", "--retry", "1",
         "--connect-timeout", "18", "--max-time", "75", "--max-filesize", "12000000", url],
        capture_output=True, check=True, timeout=160,
    )
    raw = result.stdout
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    rows = list(reader)
    if set(reader.fieldnames or ()) != set(COLUMNS) or not 1 <= len(rows) < MAXIMUM:
        raise ValueError(f"Unexpected or truncated PS1 response: {field}")
    if len({r["objID"] for r in rows}) != len(rows):
        raise ValueError(f"Repeated PS1 object identifiers: {field}")
    leaf = f"{field}-PS1-DR2.csv"
    with (root / leaf).open("xb") as writer:
        writer.write(raw)
    return dict(field=field, file=leaf, url=url, rows=len(rows), bytes=len(raw), sha256=sha256(raw).hexdigest())


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(lambda task: acquire(root, task), REGIONS.items()))
    payload = dict(schema="BKL046_ZTF_ZUBERCAL_PS1_COLOR_ACQUISITION_V1", inputs=records)
    with (root / "acquisizione-ps1.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(payload, writer, sort_keys=True, indent=2)
        writer.write("\n")
    print([(row["field"], row["rows"], row["sha256"]) for row in records])
