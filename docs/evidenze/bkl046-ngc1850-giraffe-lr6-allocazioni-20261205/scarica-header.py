import concurrent.futures
import csv
from pathlib import Path
import re
import sys
import urllib.request

root = Path(sys.argv[1])
with (root / "candidati.csv").open(newline="", encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))
ids = sorted({row["dp_id"] for row in rows
              if row["instrument"] in {"GIRAFFE", "UVES"} and "1850" in row["object"]})

def capture(archive_id):
    assert re.fullmatch(r"[A-Z]+\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}", archive_id)
    name = archive_id.replace(":", "-") + ".html"
    with urllib.request.urlopen("https://archive.eso.org/hdr?DpId=" + archive_id, timeout=16) as response:
        payload = response.read(2_000_001)
    if len(payload) > 2_000_000 or b"Invalid format" in payload or b"EXPTIME" not in payload:
        raise ValueError(f"{archive_id}: no complete FITS header response")
    with (root / "headers" / name).open("xb") as file:
        file.write(payload)
    return name

with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    completed = 0
    for _ in pool.map(capture, ids):
        completed += 1
print(f"Headers recovered: {completed}/{len(ids)}")